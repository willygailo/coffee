def test_create_user(db):
    from app.models import User
    user = User(name="Test User", email="test@example.com")
    user.set_password("TestPass123")
    db.session.add(user)
    db.session.commit()

    saved = User.query.filter_by(email="test@example.com").first()
    assert saved is not None
    assert saved.name == "Test User"
    assert saved.check_password("TestPass123")
    assert not saved.check_password("wrong")


def test_password_validation(db):
    from app.models import User
    user = User(name="Admin", email="admin@test.com")
    user.set_password("SecurePass1")
    db.session.add(user)
    db.session.commit()

    assert user.check_password("SecurePass1")
    assert not user.check_password("securepass1")


def test_menu_item_creation(db):
    from app.models import Category, MenuItem
    cat = Category(name="Coffee", icon="☕")
    db.session.add(cat)
    db.session.commit()

    item = MenuItem(
        name="Espresso",
        description="Strong black coffee",
        price=50,
        category_id=cat.id,
    )
    db.session.add(item)
    db.session.commit()

    saved = MenuItem.query.filter_by(name="Espresso").first()
    assert saved is not None
    assert saved.price == 50
    assert saved.category.name == "Coffee"
    assert saved.is_available is True


def test_order_total(db):
    from app.models import User, MenuItem, Order, OrderItem
    user = User(name="Test", email="test@test.com")
    user.set_password("Test1234")
    db.session.add(user)
    db.session.commit()

    item = MenuItem(name="Latte", price=90, category_id=1)
    db.session.add(item)
    db.session.commit()

    order = Order(user_id=user.id, total=0)
    db.session.add(order)
    db.session.flush()

    oi = OrderItem(order_id=order.id, menu_item_id=item.id,
                   item_name=item.name, quantity=2, price=item.price)
    db.session.add(oi)
    order.total = 2 * item.price
    db.session.commit()

    saved = Order.query.get(order.id)
    assert saved.total == 180
    assert len(saved.items) == 1


def test_reservation(db):
    from datetime import date, time
    from app.models import Reservation, User

    user = User(name="Test", email="test@test.com")
    user.set_password("Test1234")
    db.session.add(user)
    db.session.commit()

    res = Reservation(
        user_id=user.id,
        name="Test User",
        phone="09171234567",
        guests=4,
        date=date(2026, 6, 1),
        time=time(18, 30),
        status="pending",
    )
    db.session.add(res)
    db.session.commit()

    saved = Reservation.query.first()
    assert saved.guests == 4
    assert saved.status == "pending"


def test_review(db):
    from app.models import User, MenuItem, Review
    user = User(name="Test", email="test@test.com")
    user.set_password("Test1234")
    db.session.add(user)

    item = MenuItem(name="Cappuccino", price=80)
    db.session.add(item)
    db.session.commit()

    review = Review(user_id=user.id, menu_item_id=item.id, rating=5,
                    comment="Excellent!")
    db.session.add(review)
    db.session.commit()

    saved = Review.query.first()
    assert saved.rating == 5
    assert saved.user.name == "Test"
