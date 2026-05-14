def test_home_page(client):
    resp = client.get("/")
    assert resp.status_code == 200


def test_menu_page(client):
    resp = client.get("/menu/")
    assert resp.status_code == 200


def test_login_page(client):
    resp = client.get("/login")
    assert resp.status_code == 200


def test_register_page(client):
    resp = client.get("/register")
    assert resp.status_code == 200


def test_cart_page(client):
    resp = client.get("/order/cart")
    assert resp.status_code == 200


def test_register_user(client, db):
    resp = client.post("/register", data={
        "name": "New User",
        "email": "newuser@test.com",
        "password": "StrongPass1",
    }, follow_redirects=True)
    assert resp.status_code == 200
    assert b"Registration successful" in resp.data

    from app.models import User
    user = User.query.filter_by(email="newuser@test.com").first()
    assert user is not None
    assert user.name == "New User"


def test_register_weak_password(client, db):
    resp = client.post("/register", data={
        "name": "Weak",
        "email": "weak@test.com",
        "password": "short",
    }, follow_redirects=True)
    assert resp.status_code == 200
    assert b"at least 8 characters" in resp.data


def test_login_success(client, db):
    from app.models import User
    user = User(name="Test", email="login@test.com")
    user.set_password("LoginPass1")
    db.session.add(user)
    db.session.commit()

    resp = client.post("/login", data={
        "email": "login@test.com",
        "password": "LoginPass1",
    }, follow_redirects=True)
    assert resp.status_code == 200


def test_login_failure(client, db):
    resp = client.post("/login", data={
        "email": "nonexist@test.com",
        "password": "WrongPass1",
    }, follow_redirects=True)
    assert resp.status_code == 200
    assert b"Invalid email or password" in resp.data


def test_admin_redirects_non_admin(client, db):
    from app.models import User
    user = User(name="Regular", email="regular@test.com")
    user.set_password("Regular1")
    db.session.add(user)
    db.session.commit()

    client.post("/login", data={
        "email": "regular@test.com",
        "password": "Regular1",
    })

    resp = client.get("/admin/", follow_redirects=True)
    assert resp.status_code == 200
    assert b"Access denied" in resp.data or b"Menu" in resp.data


def test_add_to_cart(client, db):
    from app.models import MenuItem
    item = MenuItem(name="Latte", price=90)
    db.session.add(item)
    db.session.commit()

    resp = client.post("/order/add-to-cart", data={
        "item_id": item.id,
        "quantity": 2,
    }, follow_redirects=True)
    assert resp.status_code == 200

    with client.session_transaction() as session:
        cart = session.get("cart", {})
        assert str(item.id) in cart


def test_api_menu(client, db):
    from app.models import Category, MenuItem
    cat = Category(name="Coffee", icon="☕")
    db.session.add(cat)
    db.session.commit()
    item = MenuItem(name="Espresso", price=50, category_id=cat.id)
    db.session.add(item)
    db.session.commit()

    resp = client.get("/api/menu")
    assert resp.status_code == 200
    data = resp.get_json()
    assert len(data) >= 1


def test_error_handlers(client):
    resp = client.get("/nonexistent-page")
    assert resp.status_code == 404

    resp = client.get("/api/nonexistent")
    assert resp.status_code == 404
    assert resp.is_json


def test_reservation_flow(client, db):
    from datetime import date, time
    from app.models import User
    user = User(name="Test", email="res@test.com")
    user.set_password("Reserv1")
    db.session.add(user)
    db.session.commit()

    client.post("/login", data={
        "email": "res@test.com",
        "password": "Reserv1",
    })

    resp = client.post("/reservation/", data={
        "name": "Test User",
        "phone": "09171234567",
        "guests": 2,
        "date": "2026-06-15",
        "time": "19:00",
    }, follow_redirects=True)
    assert resp.status_code == 200


def test_order_checkout(client, db):
    from app.models import User, MenuItem
    user = User(name="Buyer", email="buyer@test.com")
    user.set_password("Buyer12")
    db.session.add(user)

    item = MenuItem(name="Mocha", price=110)
    db.session.add(item)
    db.session.commit()

    client.post("/login", data={
        "email": "buyer@test.com",
        "password": "Buyer12",
    })

    with client.session_transaction() as session:
        session["cart"] = {str(item.id): 1}

    resp = client.post("/order/checkout", data={
        "phone": "09170000000",
        "address": "Test Address",
    }, follow_redirects=True)
    assert resp.status_code == 200
    assert b"Order placed" in resp.data
