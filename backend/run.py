import os

from app import create_app
from app.extensions import db
from app.models import User, Category, MenuItem, Table
from app.utils.images import is_remote_image_value, resolve_menu_image_storage_path

app = create_app()

with app.app_context():
    db.create_all()

    if not User.query.filter_by(email="admin@restaurant.com").first():
        admin = User(name="Admin", email="admin@restaurant.com", is_admin=True)
        admin.set_password("admin123")
        db.session.add(admin)

    if not Category.query.first():
        categories = [
            Category(name="Coffee", icon="☕"),
            Category(name="Tea & Milk Tea", icon="🍵"),
            Category(name="Pastries", icon="🥐"),
            Category(name="Sandwiches", icon="🥪"),
            Category(name="Desserts", icon="🍰"),
            Category(name="Rice Meals", icon="🍚"),
            Category(name="Noodles", icon="🍜"),
            Category(name="Snacks", icon="🍟"),
            Category(name="Shakes & Smoothies", icon="🥤"),
            Category(name="Alcoholic Drinks", icon="🍺"),
        ]
        for cat in categories:
            db.session.add(cat)
        db.session.commit()

    if not MenuItem.query.first():
        items = [
            MenuItem(
                name="Espresso",
                description="Strong black coffee",
                price=50,
                category_id=1,
                image="https://images.unsplash.com/photo-1510707577719-ae7c14805e3a?w=400",
            ),
            MenuItem(
                name="Cappuccino",
                description="Creamy coffee with milk foam",
                price=80,
                category_id=1,
                image="https://images.unsplash.com/photo-1572442388796-11668a67e53d?w=400",
            ),
            MenuItem(
                name="Latte",
                description="Smooth coffee with steamed milk",
                price=90,
                category_id=1,
                image="https://images.unsplash.com/photo-1570968915860-54d5c301fa9f?w=400",
            ),
            MenuItem(
                name="Americano",
                description="Espresso with hot water",
                price=70,
                category_id=1,
                image="https://images.unsplash.com/photo-1514432324607-a09d9b4aefdd?w=400",
            ),
            MenuItem(
                name="Mocha",
                description="Chocolate coffee with whipped cream",
                price=110,
                category_id=1,
                image="https://images.unsplash.com/photo-1577392648658-bd9c1b7700de?w=400",
            ),
            MenuItem(
                name="Flat White",
                description="Smooth espresso with milk",
                price=95,
                category_id=1,
                image="https://images.unsplash.com/photo-1534778101976-62847782c213?w=400",
            ),
            MenuItem(
                name="Dalgona Coffee",
                description="Whipped coffee drink",
                price=100,
                category_id=1,
                image="https://images.unsplash.com/photo-1589394189498-4d4f5a2889c2?w=400",
            ),
            MenuItem(
                name="Green Tea",
                description="Refreshing Japanese green tea",
                price=60,
                category_id=2,
                image="https://images.unsplash.com/photo-1556679343-c7306c1976bc?w=400",
            ),
            MenuItem(
                name="Black Tea",
                description="Classic black tea",
                price=50,
                category_id=2,
                image="https://images.unsplash.com/photo-1576092768241-dec231879fc3?w=400",
            ),
            MenuItem(
                name="Milk Tea",
                description="Creamy milk tea with tapioca",
                price=85,
                category_id=2,
                image="https://images.unsplash.com/photo-1595981267035-7b04ca84a82d?w=400",
            ),
            MenuItem(
                name="Brown Sugar Milk Tea",
                description="Sweet brown sugar milk tea",
                price=95,
                category_id=2,
                image="https://images.unsplash.com/photo-1561336313-0bd5e31c6e20?w=400",
            ),
            MenuItem(
                name="Wintermelon Milk Tea",
                description="Sweet wintermelon drink",
                price=90,
                category_id=2,
                image="https://images.unsplash.com/photo-1553247407-23251ce81f59?w=400",
            ),
            MenuItem(
                name="Thai Tea",
                description="Thai iced tea",
                price=80,
                category_id=2,
                image="https://images.unsplash.com/photo-1582886827441-423c6f7e9f79?w=400",
            ),
            MenuItem(
                name="Croissant",
                description="Buttery French pastry",
                price=75,
                category_id=3,
                image="https://images.unsplash.com/photo-1555507036-ab1f403a85ab?w=400",
            ),
            MenuItem(
                name="Blueberry Muffin",
                description="Sweet muffin with berries",
                price=65,
                category_id=3,
                image="https://images.unsplash.com/photo-1607958996333-41aef7caefaa?w=400",
            ),
            MenuItem(
                name="Danish",
                description="Flaky pastry with cheese",
                price=80,
                category_id=3,
                image="https://images.unsplash.com/photo-1509365390695-33aee754301f?w=400",
            ),
            MenuItem(
                name="Apple Pie",
                description="Warm apple pie with cinnamon",
                price=90,
                category_id=3,
                image="https://images.unsplash.com/photo-1568571780765-9276ac8b75a2?w=400",
            ),
            MenuItem(
                name="Donut",
                description="Soft glazed donut",
                price=50,
                category_id=3,
                image="https://images.unsplash.com/photo-1551024601-564d6dbf5b66?w=400",
            ),
            MenuItem(
                name="Club Sandwich",
                description="Triple deck sandwich with bacon",
                price=150,
                category_id=4,
                image="https://images.unsplash.com/photo-1528735602780-2552fd46c7af?w=400",
            ),
            MenuItem(
                name="Chicken Panini",
                description="Grilled chicken sandwich",
                price=140,
                category_id=4,
                image="https://images.unsplash.com/photo-1520072959219-c595dc870360?w=400",
            ),
            MenuItem(
                name="BLT Sandwich",
                description="Bacon lettuce tomato",
                price=130,
                category_id=4,
                image="https://images.unsplash.com/photo-1619860860774-1428ddd0ee37?w=400",
            ),
            MenuItem(
                name="Tuna Sandwich",
                description="Fresh tuna salad sandwich",
                price=120,
                category_id=4,
                image="https://images.unsplash.com/photo-1485451456034-3f9391c6f769?w=400",
            ),
            MenuItem(
                name="Chocolate Cake",
                description="Rich moist chocolate cake",
                price=120,
                category_id=5,
                image="https://images.unsplash.com/photo-1578985545062-69928b1d9587?w=400",
            ),
            MenuItem(
                name="Cheesecake",
                description="Creamy New York cheesecake",
                price=110,
                category_id=5,
                image="https://images.unsplash.com/photo-1533134242443-d4fd215305ad?w=400",
            ),
            MenuItem(
                name="Tiramisu",
                description="Italian coffee dessert",
                price=140,
                category_id=5,
                image="https://images.unsplash.com/photo-1571877227200-a0d98ea607e9?w=400",
            ),
            MenuItem(
                name="Brownie",
                description="Chocolate brownie with nuts",
                price=85,
                category_id=5,
                image="https://images.unsplash.com/photo-1606313564200-e75d5e30476c?w=400",
            ),
            MenuItem(
                name="Ice Cream",
                description="Vanilla ice cream scoop",
                price=60,
                category_id=5,
                image="https://images.unsplash.com/photo-1497034825429-c343d7c6a68f?w=400",
            ),
            MenuItem(
                name="Sinangag",
                description="Fried rice with garlic",
                price=80,
                category_id=6,
                image="https://images.unsplash.com/photo-1603006905003-be475563bc59?w=400",
            ),
            MenuItem(
                name="Tapa Rice",
                description="Cured beef with fried rice",
                price=150,
                category_id=6,
                image="https://images.unsplash.com/photo-1544025162-d76694265947?w=400",
            ),
            MenuItem(
                name="Lechon Rice",
                description="Roasted pork with rice",
                price=180,
                category_id=6,
                image="https://images.unsplash.com/photo-1585937421612-70a008356fbe?w=400",
            ),
            MenuItem(
                name="Adobo Rice",
                description="Adobo chicken with rice",
                price=140,
                category_id=6,
                image="https://images.unsplash.com/photo-1599940824399-b87987ceb72a?w=400",
            ),
            MenuItem(
                name="Silog",
                description="Egg, sinangag, and meat",
                price=120,
                category_id=6,
                image="https://images.unsplash.com/photo-1529692236671-f1f6cf9683ba?w=400",
            ),
            MenuItem(
                name="Pancit Canton",
                description="Stir-fried noodles",
                price=130,
                category_id=7,
                image="https://images.unsplash.com/photo-1612927601601-6638404737ce?w=400",
            ),
            MenuItem(
                name="Pancit Palabok",
                description="Noodles with shrimp sauce",
                price=140,
                category_id=7,
                image="https://images.unsplash.com/photo-1599974579688-8dbdd335c77f?w=400",
            ),
            MenuItem(
                name="Sopas",
                description="Creamy macaroni soup",
                price=110,
                category_id=7,
                image="https://images.unsplash.com/photo-1547592166-23ac45744acd?w=400",
            ),
            MenuItem(
                name="Caldo",
                description="Chicken soup with vegetables",
                price=100,
                category_id=7,
                image="https://images.unsplash.com/photo-1603105037880-880cd4edfb0d?w=400",
            ),
            MenuItem(
                name="French Fries",
                description="Crispy golden fries",
                price=75,
                category_id=8,
                image="https://images.unsplash.com/photo-1573080496219-bb080dd4f877?w=400",
            ),
            MenuItem(
                name="Nachos",
                description="Crispy nachos with cheese",
                price=120,
                category_id=8,
                image="https://images.unsplash.com/photo-1513456852971-30c0b8199d4d?w=400",
            ),
            MenuItem(
                name="Chicken Wings",
                description="Spicy chicken wings",
                price=180,
                category_id=8,
                image="https://images.unsplash.com/photo-1608039829572-9c8ee9d14ce6?w=400",
            ),
            MenuItem(
                name="Onion Rings",
                description="Crispy fried onion rings",
                price=90,
                category_id=8,
                image="https://images.unsplash.com/photo-1639024471283-03518883512d?w=400",
            ),
            MenuItem(
                name="Mango Shake",
                description="Fresh mango shake",
                price=90,
                category_id=9,
                image="https://images.unsplash.com/photo-1623065422902-30a2d299bbe4?w=400",
            ),
            MenuItem(
                name="Strawberry Shake",
                description="Sweet strawberry shake",
                price=90,
                category_id=9,
                image="https://images.unsplash.com/photo-1553450897-76649baf6dc3?w=400",
            ),
            MenuItem(
                name="Banana Shake",
                description="Creamy banana shake",
                price=85,
                category_id=9,
                image="https://images.unsplash.com/photo-1625473297641-1b5f3a565453?w=400",
            ),
            MenuItem(
                name="Chocolate Shake",
                description="Rich chocolate shake",
                price=95,
                category_id=9,
                image="https://images.unsplash.com/photo-1579954115545-a95591f28bfc?w=400",
            ),
            MenuItem(
                name="Blueberry Smoothie",
                description="Healthy blueberry smoothie",
                price=100,
                category_id=9,
                image="https://images.unsplash.com/photo-1553530666-ba11a7da3888?w=400",
            ),
        ]
        for item in items:
            db.session.add(item)
        db.session.commit()

    alcohol_category = Category.query.filter_by(name="Alcoholic Drinks").first()
    if not alcohol_category:
        alcohol_category = Category(name="Alcoholic Drinks", icon="🍺")
        db.session.add(alcohol_category)
        db.session.commit()

    popular_alcoholic_items = [
        {
            "name": "San Miguel Pale Pilsen",
            "description": "Classic Filipino lager with a crisp finish. 18+ only.",
            "price": 95,
        },
        {
            "name": "Red Horse Beer",
            "description": "Strong and malty local favorite with a bold kick. 18+ only.",
            "price": 110,
        },
        {
            "name": "Heineken Beer",
            "description": "Smooth imported lager served ice cold. 18+ only.",
            "price": 140,
        },
        {
            "name": "Mojito",
            "description": "Refreshing mint, lime, and rum cocktail. 18+ only.",
            "price": 180,
        },
        {
            "name": "Margarita",
            "description": "Popular citrus tequila cocktail with a salted rim. 18+ only.",
            "price": 190,
        },
        {
            "name": "Whiskey Sour",
            "description": "Bold whiskey cocktail balanced with citrus notes. 18+ only.",
            "price": 210,
        },
        {
            "name": "Gin and Tonic",
            "description": "Light and bubbly classic highball with lime. 18+ only.",
            "price": 170,
        },
        {
            "name": "Red Wine Sangria",
            "description": "Chilled red wine punch with fruit flavors. 18+ only.",
            "price": 220,
        },
    ]

    existing_alcohol_items = {
        name
        for (name,) in db.session.query(MenuItem.name)
        .filter(MenuItem.name.in_([item["name"] for item in popular_alcoholic_items]))
        .all()
    }
    created_alcohol_items = False
    for item_data in popular_alcoholic_items:
        if item_data["name"] in existing_alcohol_items:
            continue

        db.session.add(
            MenuItem(
                category_id=alcohol_category.id,
                image=None,
                **item_data,
            )
        )
        created_alcohol_items = True

    if created_alcohol_items:
        db.session.commit()

    if not Table.query.first():
        tables = [
            Table(table_number="T1", capacity=2),
            Table(table_number="T2", capacity=2),
            Table(table_number="T3", capacity=4),
            Table(table_number="T4", capacity=4),
            Table(table_number="T5", capacity=6),
            Table(table_number="T6", capacity=6),
            Table(table_number="T7", capacity=8),
            Table(table_number="T8", capacity=8),
        ]
        for table in tables:
            db.session.add(table)
        db.session.commit()

    image_updates = False
    for item in MenuItem.query.all():
        current_image = (item.image or "").strip()
        normalized_image = resolve_menu_image_storage_path(current_image, item.name)

        if normalized_image and current_image != normalized_image:
            item.image = normalized_image
            image_updates = True
            continue

        if current_image and is_remote_image_value(current_image):
            item.image = None
            image_updates = True

    if image_updates:
        db.session.commit()

    print("✅ Database initialized!")


def env_truthy(name, default=False):
    value = os.getenv(name)
    if value is None:
        return default

    return value.strip().lower() in {"1", "true", "yes", "on"}


if __name__ == "__main__":
    app.run(
        host=os.getenv("HOST", "0.0.0.0"),
        port=int(os.getenv("PORT", "5000")),
        debug=env_truthy("FLASK_DEBUG", default=False),
    )
