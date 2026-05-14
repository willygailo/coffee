def test_password_reset_flow(client, db):
    from app.models import User
    user = User(name="Reset User", email="reset@test.com")
    user.set_password("OldPass1")
    db.session.add(user)
    db.session.commit()

    resp = client.post("/forgot-password", data={
        "email": "reset@test.com",
    }, follow_redirects=True)
    assert resp.status_code == 200

    saved = User.query.filter_by(email="reset@test.com").first()
    assert saved.reset_token is not None

    resp = client.post(f"/reset-password/{saved.reset_token}", data={
        "password": "NewStrPass1",
    }, follow_redirects=True)
    assert resp.status_code == 200
    assert b"Password reset successful" in resp.data

    saved2 = User.query.filter_by(email="reset@test.com").first()
    assert saved2.check_password("NewStrPass1")
    assert saved2.reset_token is None


def test_password_reset_invalid_token(client, db):
    resp = client.get("/reset-password/invalidtoken123", follow_redirects=True)
    assert resp.status_code == 200
    assert b"Invalid or expired" in resp.data


def test_password_reset_weak_password(client, db):
    from app.models import User
    user = User(name="Test", email="weakreset@test.com")
    user.set_password("OldPass1")
    db.session.add(user)
    db.session.commit()

    client.post("/forgot-password", data={"email": "weakreset@test.com"})

    saved = User.query.filter_by(email="weakreset@test.com").first()
    resp = client.post(f"/reset-password/{saved.reset_token}", data={
        "password": "short",
    }, follow_redirects=True)
    assert resp.status_code == 200
    assert b"at least 8 characters" in resp.data


def test_forgot_password_nonexistent_email(client, db):
    resp = client.post("/forgot-password", data={
        "email": "nobody@test.com",
    }, follow_redirects=True)
    assert resp.status_code == 200
    assert b"If that email is registered" in resp.data


def test_profile_update(client, db):
    from app.models import User
    user = User(name="Old Name", email="profile@test.com")
    user.set_password("Profile1")
    db.session.add(user)
    db.session.commit()

    client.post("/login", data={
        "email": "profile@test.com",
        "password": "Profile1",
    })

    resp = client.post("/profile", data={
        "name": "New Name",
        "phone": "09170000000",
        "password": "",
        "new_password": "",
    }, follow_redirects=True)
    assert resp.status_code == 200
    assert b"Profile updated" in resp.data

    saved = User.query.filter_by(email="profile@test.com").first()
    assert saved.name == "New Name"
    assert saved.phone == "09170000000"


def test_profile_change_password(client, db):
    from app.models import User
    user = User(name="Pass User", email="passchange@test.com")
    user.set_password("OldPass1")
    db.session.add(user)
    db.session.commit()

    client.post("/login", data={
        "email": "passchange@test.com",
        "password": "OldPass1",
    })

    resp = client.post("/profile", data={
        "name": "Pass User",
        "password": "OldPass1",
        "new_password": "NewStrPass1",
    }, follow_redirects=True)
    assert resp.status_code == 200

    saved = User.query.filter_by(email="passchange@test.com").first()
    assert saved.check_password("NewStrPass1")
