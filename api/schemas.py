"""Pydantic schemas for API."""
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field


# ----- Menu -----
class CategoryResponse(BaseModel):
    """Category in menu response."""
    id: int
    name: str
    slug: str
    icon: str
    sort_order: int
    items_count: int = 0


class MenuItemResponse(BaseModel):
    """Menu item in response."""
    id: int
    category_id: int
    name: str
    description: Optional[str] = None
    points: int
    image_url: Optional[str] = None
    is_available: bool


class CategoryWithItemsResponse(BaseModel):
    """Category with menu items."""
    id: int
    name: str
    slug: str
    icon: str
    sort_order: int
    items: list[MenuItemResponse]


# ----- Orders -----
class CartItem(BaseModel):
    """Item in cart for order."""
    menu_item_id: int
    quantity: int = Field(ge=1, le=10)


class CreateOrderRequest(BaseModel):
    """Request to create order."""
    telegram_id: int
    username: Optional[str] = None
    first_name: str = ""
    last_name: Optional[str] = None
    items: list[CartItem]
    comment: Optional[str] = None


class OrderItemResponse(BaseModel):
    """Order item in response."""
    id: int
    menu_item_name: str
    quantity: int
    points: int


class OrderResponse(BaseModel):
    """Order in response."""
    id: int
    status: str
    total_points: int
    comment: Optional[str] = None
    created_at: datetime
    items: list[OrderItemResponse] = []


class OrderListResponse(BaseModel):
    """Order with user info."""
    id: int
    status: str
    total_points: int
    comment: Optional[str] = None
    created_at: datetime
    user_name: str
    user_username: Optional[str] = None
    items: list[OrderItemResponse] = []
