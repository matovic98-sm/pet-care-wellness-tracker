import sqlite3


RECOVERY_QUESTION = "What was the name of your first pet?"


def register_user(client, username="testuser", password="testpass123"):
    return client.post(
        "/register",
        data={
            "username": username,
            "password": password,
            "confirm_password": password,
            "recovery_question": RECOVERY_QUESTION,
            "recovery_answer": "Buddy",
        },
        follow_redirects=True,
    )


def test_registration_creates_user_and_logs_them_in(app, client):
    response = register_user(client)

    assert response.status_code == 200

    with client.session_transaction() as session:
        assert session.get("username") == "testuser"
        assert session.get("user_id") is not None

    with sqlite3.connect(app.config["DATABASE"]) as connection:
        user = connection.execute(
            "SELECT username, password_hash FROM users WHERE username = ?",
            ("testuser",),
        ).fetchone()

    assert user is not None
    assert user[0] == "testuser"
    assert user[1] != "testpass123"


def test_registration_rejects_short_username(client):
    response = register_user(client, username="ab")

    assert response.status_code == 200
    assert b"Username must be at least 3 characters long." in response.data


def test_registration_rejects_short_password(client):
    response = client.post(
        "/register",
        data={
            "username": "testuser",
            "password": "short",
            "confirm_password": "short",
            "recovery_question": RECOVERY_QUESTION,
            "recovery_answer": "Buddy",
        },
        follow_redirects=True,
    )

    assert b"Password must be at least 8 characters long." in response.data


def test_registration_rejects_duplicate_username(client):
    register_user(client)

    response = register_user(client)

    assert b"That username is already taken." in response.data


def test_login_with_valid_credentials(client):
    register_user(client)

    client.post("/logout")

    response = client.post(
        "/login",
        data={
            "username": "testuser",
            "password": "testpass123",
        },
        follow_redirects=True,
    )

    assert response.status_code == 200

    with client.session_transaction() as session:
        assert session.get("username") == "testuser"
        assert session.get("user_id") is not None


def test_login_rejects_incorrect_password(client):
    register_user(client)

    client.post("/logout")

    response = client.post(
        "/login",
        data={
            "username": "testuser",
            "password": "wrongpassword",
        },
        follow_redirects=True,
    )

    assert b"Invalid username or password." in response.data

    with client.session_transaction() as session:
        assert "user_id" not in session


def test_logout_clears_session(client):
    register_user(client)

    response = client.post("/logout", follow_redirects=True)

    assert response.status_code == 200

    with client.session_transaction() as session:
        assert "user_id" not in session
        assert "username" not in session
