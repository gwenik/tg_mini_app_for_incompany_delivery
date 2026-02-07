"""API routes for Mini App and Admin."""
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Query, Request

import config
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from database.db import get_session
from database.models import Category, MenuItem, Order, OrderItem, User
from api.schemas import (
    CategoryWithItemsResponse,
    CreateOrderRequest,
    MenuItemResponse,
    OrderItemResponse,
    OrderListResponse,
    OrderResponse,
)

api_router = APIRouter(prefix="/api", tags=["api"])
admin_router = APIRouter(prefix="/admin/api", tags=["admin"])


# ----- Helper for session -----
async def get_db():
    """Dependency for database session."""
    async with get_session() as session:
        yield session


# ----- Public API (Mini App) -----


@api_router.get("/menu", response_model=list[CategoryWithItemsResponse])
async def get_menu(session: AsyncSession = Depends(get_db)):
    """Get full menu with categories and items."""
    result = await session.execute(
        select(Category)
        .where(Category.is_active == True)
        .order_by(Category.sort_order)
    )
    categories = result.scalars().all()

    response = []
    for cat in categories:
        items_result = await session.execute(
            select(MenuItem)
            .where(MenuItem.category_id == cat.id, MenuItem.is_available == True)
            .order_by(MenuItem.sort_order)
        )
        items = items_result.scalars().all()
        response.append(
            CategoryWithItemsResponse(
                id=cat.id,
                name=cat.name,
                slug=cat.slug,
                icon=cat.icon,
                sort_order=cat.sort_order,
                items=[
                    MenuItemResponse(
                        id=item.id,
                        category_id=item.category_id,
                        name=item.name,
                        description=item.description,
                        points=item.points,
                        image_url=item.image_url,
                        is_available=item.is_available,
                    )
                    for item in items
                ],
            )
        )
    return response


@api_router.post("/orders", response_model=OrderResponse)
async def create_order(
    data: CreateOrderRequest,
    session: AsyncSession = Depends(get_db),
):
    """Create new order."""
    # Get or create user
    user_result = await session.execute(
        select(User).where(User.telegram_id == data.telegram_id)
    )
    user = user_result.scalar_one_or_none()
    if not user:
        user = User(
            telegram_id=data.telegram_id,
            username=data.username,
            first_name=data.first_name,
            last_name=data.last_name,
        )
        session.add(user)
        await session.flush()
    else:
        user.username = data.username or user.username
        user.first_name = data.first_name or user.first_name
        user.last_name = data.last_name or user.last_name

    total_points = 0
    order_items = []

    for cart_item in data.items:
        item_result = await session.execute(
            select(MenuItem).where(
                MenuItem.id == cart_item.menu_item_id,
                MenuItem.is_available == True,
            )
        )
        menu_item = item_result.scalar_one_or_none()
        if not menu_item:
            raise HTTPException(
                status_code=400,
                detail=f"Товар id={cart_item.menu_item_id} не найден или недоступен",
            )

        points = menu_item.points * cart_item.quantity
        total_points += points
        order_items.append(
            OrderItem(
                menu_item_id=menu_item.id,
                menu_item_name=menu_item.name,
                quantity=cart_item.quantity,
                points=points,
            )
        )

    order = Order(
        user_id=user.id,
        status="pending",
        comment=data.comment,
        total_points=total_points,
        items=order_items,
    )
    session.add(order)
    await session.flush()
    await session.refresh(order)

    return OrderResponse(
        id=order.id,
        status=order.status,
        total_points=order.total_points,
        comment=order.comment,
        created_at=order.created_at,
        items=[
            OrderItemResponse(
                id=oi.id,
                menu_item_name=oi.menu_item_name,
                quantity=oi.quantity,
                points=oi.points,
            )
            for oi in order.items
        ],
    )


@api_router.get("/orders/{telegram_id}", response_model=list[OrderResponse])
async def get_my_orders(
    telegram_id: int,
    limit: int = Query(20, ge=1, le=50),
    session: AsyncSession = Depends(get_db),
):
    """Get orders for user by telegram_id."""
    user_result = await session.execute(
        select(User).where(User.telegram_id == telegram_id)
    )
    user = user_result.scalar_one_or_none()
    if not user:
        return []

    result = await session.execute(
        select(Order)
        .where(Order.user_id == user.id)
        .order_by(Order.created_at.desc())
        .limit(limit)
    )
    orders = result.scalars().all()

    return [
        OrderResponse(
            id=o.id,
            status=o.status,
            total_points=o.total_points,
            comment=o.comment,
            created_at=o.created_at,
            items=[
                OrderItemResponse(
                    id=oi.id,
                    menu_item_name=oi.menu_item_name,
                    quantity=oi.quantity,
                    points=oi.points,
                )
                for oi in o.items
            ],
        )
        for o in orders
    ]


# ----- Admin API -----


def verify_admin_secret(request: Request) -> None:
    """Verify admin secret from header or query."""
    secret = request.headers.get("X-Admin-Secret") or request.query_params.get(
        "secret"
    )
    if secret != config.ADMIN_SECRET:
        raise HTTPException(status_code=403, detail="Доступ запрещён")


@admin_router.get("/orders", response_model=list[OrderListResponse])
async def admin_get_orders(
    request: Request,
    status: str | None = Query(None),
    limit: int = Query(50, ge=1, le=100),
    session: AsyncSession = Depends(get_db),
):
    """Get all orders for admin."""
    verify_admin_secret(request)

    query = select(Order).order_by(Order.created_at.desc()).limit(limit)
    if status:
        query = query.where(Order.status == status)
    result = await session.execute(query)
    orders = result.scalars().all()

    response = []
    for o in orders:
        await session.refresh(o, ["user", "items"])
        user_name = f"{o.user.first_name} {o.user.last_name or ''}".strip()
        response.append(
            OrderListResponse(
                id=o.id,
                status=o.status,
                total_points=o.total_points,
                comment=o.comment,
                created_at=o.created_at,
                user_name=user_name or "Без имени",
                user_username=o.user.username,
                items=[
                    OrderItemResponse(
                        id=oi.id,
                        menu_item_name=oi.menu_item_name,
                        quantity=oi.quantity,
                        points=oi.points,
                    )
                    for oi in o.items
                ],
            )
        )
    return response


@admin_router.patch("/orders/{order_id}/status")
async def admin_update_order_status(
    order_id: int,
    request: Request,
    status: str = Query(..., pattern="^(pending|accepted|preparing|ready|completed|cancelled)$"),
    session: AsyncSession = Depends(get_db),
):
    """Update order status."""
    verify_admin_secret(request)

    result = await session.execute(select(Order).where(Order.id == order_id))
    order = result.scalar_one_or_none()
    if not order:
        raise HTTPException(status_code=404, detail="Заказ не найден")

    order.status = status
    order.updated_at = datetime.utcnow()
    await session.flush()
    return {"id": order.id, "status": order.status}


@admin_router.get("/menu", response_model=list)
async def admin_get_menu(
    request: Request,
    session: AsyncSession = Depends(get_db),
):
    """Get full menu for admin (with inactive)."""
    verify_admin_secret(request)

    result = await session.execute(
        select(Category).order_by(Category.sort_order)
    )
    categories = result.scalars().all()
    response = []
    for cat in categories:
        items_result = await session.execute(
            select(MenuItem)
            .where(MenuItem.category_id == cat.id)
            .order_by(MenuItem.sort_order)
        )
        items = items_result.scalars().all()
        response.append(
            {
                "id": cat.id,
                "name": cat.name,
                "slug": cat.slug,
                "icon": cat.icon,
                "is_active": cat.is_active,
                "items": [
                    {
                        "id": i.id,
                        "name": i.name,
                        "description": i.description,
                        "points": i.points,
                        "is_available": i.is_available,
                    }
                    for i in items
                ],
            }
        )
    return response


@admin_router.post("/menu/items")
async def admin_add_menu_item(
    request: Request,
    session: AsyncSession = Depends(get_db),
):
    """Add new menu item."""
    verify_admin_secret(request)
    data = await request.json()

    category_id = data.get("category_id")
    if not category_id:
        raise HTTPException(status_code=400, detail="category_id required")

    item = MenuItem(
        category_id=category_id,
        name=data.get("name", "Новый товар"),
        description=data.get("description"),
        points=int(data.get("points", 0)),
        is_available=data.get("is_available", True),
    )
    session.add(item)
    await session.flush()
    await session.refresh(item)
    return {"id": item.id, "name": item.name}


@admin_router.patch("/menu/items/{item_id}")
async def admin_update_menu_item(
    item_id: int,
    request: Request,
    session: AsyncSession = Depends(get_db),
):
    """Update menu item."""
    verify_admin_secret(request)
    data = await request.json()

    result = await session.execute(select(MenuItem).where(MenuItem.id == item_id))
    item = result.scalar_one_or_none()
    if not item:
        raise HTTPException(status_code=404, detail="Товар не найден")

    if "name" in data:
        item.name = data["name"]
    if "description" in data:
        item.description = data["description"]
    if "points" in data:
        item.points = int(data["points"])
    if "is_available" in data:
        item.is_available = bool(data["is_available"])

    await session.flush()
    return {"id": item.id, "name": item.name}


@admin_router.delete("/menu/items/{item_id}")
async def admin_delete_menu_item(
    item_id: int,
    request: Request,
    session: AsyncSession = Depends(get_db),
):
    """Delete menu item."""
    verify_admin_secret(request)

    result = await session.execute(select(MenuItem).where(MenuItem.id == item_id))
    item = result.scalar_one_or_none()
    if not item:
        raise HTTPException(status_code=404, detail="Товар не найден")

    await session.delete(item)
    await session.flush()
    return {"deleted": item_id}
