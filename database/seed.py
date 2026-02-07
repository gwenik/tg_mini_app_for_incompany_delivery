"""Seed database with initial menu data."""
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from database.models import Category, MenuItem


async def seed_database(session: AsyncSession) -> None:
    """Populate database with initial categories and menu items."""
    result = await session.execute(select(Category))
    if result.scalars().first():
        return  # Already seeded

    categories_data = [
        {"name": "Еда", "slug": "food", "icon": "🍽️", "sort_order": 1},
        {"name": "Кофе", "slug": "coffee", "icon": "☕", "sort_order": 2},
        {"name": "Снеки", "slug": "snacks", "icon": "🍪", "sort_order": 3},
    ]

    menu_data = [
        # Еда
        ("food", "Сэндвич с курицей", "Свежий сэндвич с куриной грудкой, овощами и соусом", 0),
        ("food", "Паста Карбонара", "Классическая паста с беконом и сливочным соусом", 0),
        ("food", "Салат Цезарь", "Листья салата, курица, пармезан, соус Цезарь", 0),
        ("food", "Суп дня", "Домашний суп по рецепту шеф-повара", 0),
        ("food", "Омлет с сыром", "Нежный омлет с сыром и зеленью", 0),
        # Кофе
        ("coffee", "Эспрессо", "Классический эспрессо 30 мл", 0),
        ("coffee", "Капучино", "Эспрессо с молочной пенкой", 0),
        ("coffee", "Латте", "Нежный кофе с большим количеством молока", 0),
        ("coffee", "Американо", "Эспрессо с горячей водой", 0),
        ("coffee", "Раф кофе", "Кофе со сливками и ванилью", 0),
        ("coffee", "Какао", "Горячий шоколадный напиток", 0),
        # Снеки
        ("snacks", "Печенье", "Домашнее овсяное печенье", 0),
        ("snacks", "Круассан", "Свежий французский круассан", 0),
        ("snacks", "Фрукты", "Сезонные фрукты (яблоко, банан, апельсин)", 0),
        ("snacks", "Батончик мюсли", "Злаковый батончик с орехами и сухофруктами", 0),
        ("snacks", "Чипсы", "Картофельные чипсы 100г", 0),
    ]

    # Create categories
    slug_to_id = {}
    for cat in categories_data:
        category = Category(**cat)
        session.add(category)
        await session.flush()
        slug_to_id[category.slug] = category.id

    # Create menu items
    for i, (slug, name, desc, points) in enumerate(menu_data):
        item = MenuItem(
            category_id=slug_to_id[slug],
            name=name,
            description=desc,
            points=points,
            sort_order=i + 1,
        )
        session.add(item)

    await session.commit()
