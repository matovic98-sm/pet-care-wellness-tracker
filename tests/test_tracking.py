import sqlite3

from test_auth import register_user
from test_pets import add_pet, get_pet_id


def test_user_can_add_care_activity(app, client):
    register_user(client)
    add_pet(client)

    pet_id = get_pet_id(app, "Milo")

    response = client.post(
        "/activities/add",
        data={
            "pet_id": str(pet_id),
            "title": "Morning feeding",
            "activity_type": "Feeding & Nutrition",
            "activity_date": "2026-12-15",
            "notes": "Test feeding activity",
            "is_important": "0",
        },
        follow_redirects=True,
    )

    assert response.status_code == 200

    with sqlite3.connect(app.config["DATABASE"]) as connection:
        activity = connection.execute(
            """
            SELECT pet_id, title, activity_type, activity_date, notes
            FROM care_activities
            """
        ).fetchone()

    assert activity == (
        pet_id,
        "Morning feeding",
        "Feeding & Nutrition",
        "2026-12-15",
        "Test feeding activity",
    )


def test_user_can_add_wellness_observation(app, client):
    register_user(client)
    add_pet(client)

    pet_id = get_pet_id(app, "Milo")

    response = client.post(
        "/observations/add",
        data={
            "pet_id": str(pet_id),
            "observation_date": "2026-12-15",
            "category": "Exercise & Activity",
            "title": "Increased activity",
            "description": "Milo was more active than usual.",
            "is_important": "0",
        },
        follow_redirects=True,
    )

    assert response.status_code == 200

    with sqlite3.connect(app.config["DATABASE"]) as connection:
        observation = connection.execute(
            """
            SELECT pet_id, observation_date, category, title, description
            FROM wellness_observations
            WHERE title = ?
            """,
            ("Increased activity",),
        ).fetchone()

    assert observation == (
        pet_id,
        "2026-12-15",
        "Exercise & Activity",
        "Increased activity",
        "Milo was more active than usual.",
    )


def test_user_can_edit_care_activity(app, client):
    register_user(client)
    add_pet(client)

    pet_id = get_pet_id(app, "Milo")

    client.post(
        "/activities/add",
        data={
            "pet_id": str(pet_id),
            "title": "Morning feeding",
            "activity_type": "Feeding & Nutrition",
            "activity_date": "2026-12-15",
            "notes": "Original notes",
        },
    )

    with sqlite3.connect(app.config["DATABASE"]) as connection:
        activity_id = connection.execute(
            "SELECT id FROM care_activities"
        ).fetchone()[0]

    response = client.post(
        f"/activities/edit/{activity_id}",
        data={
            "title": "Updated feeding",
            "activity_type": "Feeding & Nutrition",
            "activity_date": "2026-12-16",
            "notes": "Updated notes",
        },
        follow_redirects=True,
    )

    assert response.status_code == 200

    with sqlite3.connect(app.config["DATABASE"]) as connection:
        activity = connection.execute(
            """
            SELECT title, activity_date, notes
            FROM care_activities
            WHERE id = ?
            """,
            (activity_id,),
        ).fetchone()

    assert activity == (
        "Updated feeding",
        "2026-12-16",
        "Updated notes",
    )


def test_user_can_edit_wellness_observation(app, client):
    register_user(client)
    add_pet(client)

    pet_id = get_pet_id(app, "Milo")

    client.post(
        "/observations/add",
        data={
            "pet_id": str(pet_id),
            "observation_date": "2026-12-15",
            "category": "Exercise & Activity",
            "title": "Original observation",
            "description": "Original description",
        },
    )

    with sqlite3.connect(app.config["DATABASE"]) as connection:
        observation_id = connection.execute(
            """
            SELECT id
            FROM wellness_observations
            WHERE title = ?
            """,
            ("Original observation",),
        ).fetchone()[0]

    response = client.post(
        f"/observations/edit/{observation_id}",
        data={
            "observation_date": "2026-12-16",
            "category": "Exercise & Activity",
            "title": "Updated observation",
            "description": "Updated description",
        },
        follow_redirects=True,
    )

    assert response.status_code == 200

    with sqlite3.connect(app.config["DATABASE"]) as connection:
        observation = connection.execute(
            """
            SELECT title, observation_date, description
            FROM wellness_observations
            WHERE id = ?
            """,
            (observation_id,),
        ).fetchone()

    assert observation == (
        "Updated observation",
        "2026-12-16",
        "Updated description",
    )


def test_user_can_delete_care_activity(app, client):
    register_user(client)
    add_pet(client)

    pet_id = get_pet_id(app, "Milo")

    client.post(
        "/activities/add",
        data={
            "pet_id": str(pet_id),
            "title": "Morning feeding",
            "activity_type": "Feeding & Nutrition",
            "activity_date": "2026-12-15",
            "notes": "Test activity",
        },
    )

    with sqlite3.connect(app.config["DATABASE"]) as connection:
        activity_id = connection.execute(
            "SELECT id FROM care_activities"
        ).fetchone()[0]

    response = client.post(
        f"/activities/delete/{activity_id}",
        follow_redirects=True,
    )

    assert response.status_code == 200

    with sqlite3.connect(app.config["DATABASE"]) as connection:
        activity = connection.execute(
            "SELECT id FROM care_activities WHERE id = ?",
            (activity_id,),
        ).fetchone()

    assert activity is None


def test_user_can_delete_wellness_observation(app, client):
    register_user(client)
    add_pet(client)

    pet_id = get_pet_id(app, "Milo")

    client.post(
        "/observations/add",
        data={
            "pet_id": str(pet_id),
            "observation_date": "2026-12-15",
            "category": "Exercise & Activity",
            "title": "Test observation",
            "description": "Test description",
        },
    )

    with sqlite3.connect(app.config["DATABASE"]) as connection:
        observation_id = connection.execute(
            """
            SELECT id
            FROM wellness_observations
            WHERE title = ?
            """,
            ("Test observation",),
        ).fetchone()[0]

    response = client.post(
        f"/observations/delete/{observation_id}",
        follow_redirects=True,
    )

    assert response.status_code == 200

    with sqlite3.connect(app.config["DATABASE"]) as connection:
        observation = connection.execute(
            "SELECT id FROM wellness_observations WHERE id = ?",
            (observation_id,),
        ).fetchone()

    assert observation is None


def test_user_cannot_edit_another_users_care_activity(app, client):
    register_user(client, username="firstuser")
    add_pet(client)

    pet_id = get_pet_id(app, "Milo")

    client.post(
        "/activities/add",
        data={
            "pet_id": str(pet_id),
            "title": "Original feeding",
            "activity_type": "Feeding & Nutrition",
            "activity_date": "2026-12-15",
            "notes": "Original notes",
        },
    )

    with sqlite3.connect(app.config["DATABASE"]) as connection:
        activity_id = connection.execute(
            "SELECT id FROM care_activities"
        ).fetchone()[0]

    client.post("/logout")
    register_user(client, username="seconduser")

    response = client.post(
        f"/activities/edit/{activity_id}",
        data={
            "title": "Changed feeding",
            "activity_type": "Feeding & Nutrition",
            "activity_date": "2026-12-16",
            "notes": "Changed by another user",
        },
        follow_redirects=True,
    )

    assert response.status_code == 200

    with sqlite3.connect(app.config["DATABASE"]) as connection:
        activity = connection.execute(
            "SELECT title, notes FROM care_activities WHERE id = ?",
            (activity_id,),
        ).fetchone()

    assert activity == ("Original feeding", "Original notes")


def test_user_cannot_edit_another_users_wellness_observation(app, client):
    register_user(client, username="firstuser")
    add_pet(client)

    pet_id = get_pet_id(app, "Milo")

    client.post(
        "/observations/add",
        data={
            "pet_id": str(pet_id),
            "observation_date": "2026-12-15",
            "category": "Exercise & Activity",
            "title": "Original observation",
            "description": "Original description",
        },
    )

    with sqlite3.connect(app.config["DATABASE"]) as connection:
        observation_id = connection.execute(
            """
            SELECT id
            FROM wellness_observations
            WHERE title = ?
            """,
            ("Original observation",),
        ).fetchone()[0]

    client.post("/logout")
    register_user(client, username="seconduser")

    response = client.post(
        f"/observations/edit/{observation_id}",
        data={
            "observation_date": "2026-12-16",
            "category": "Exercise & Activity",
            "title": "Changed observation",
            "description": "Changed by another user",
        },
        follow_redirects=True,
    )

    assert response.status_code == 200

    with sqlite3.connect(app.config["DATABASE"]) as connection:
        observation = connection.execute(
            "SELECT title, description FROM wellness_observations WHERE id = ?",
            (observation_id,),
        ).fetchone()

    assert observation == (
        "Original observation",
        "Original description",
    )


def test_user_cannot_delete_another_users_care_activity(app, client):
    register_user(client, username="firstuser")
    add_pet(client)

    pet_id = get_pet_id(app, "Milo")

    client.post(
        "/activities/add",
        data={
            "pet_id": str(pet_id),
            "title": "Morning feeding",
            "activity_type": "Feeding & Nutrition",
            "activity_date": "2026-12-15",
            "notes": "Original notes",
        },
    )

    with sqlite3.connect(app.config["DATABASE"]) as connection:
        activity_id = connection.execute(
            "SELECT id FROM care_activities"
        ).fetchone()[0]

    client.post("/logout")
    register_user(client, username="seconduser")

    response = client.post(
        f"/activities/delete/{activity_id}",
        follow_redirects=True,
    )

    assert response.status_code == 200

    with sqlite3.connect(app.config["DATABASE"]) as connection:
        activity = connection.execute(
            "SELECT title FROM care_activities WHERE id = ?",
            (activity_id,),
        ).fetchone()

    assert activity == ("Morning feeding",)


def test_user_cannot_delete_another_users_wellness_observation(app, client):
    register_user(client, username="firstuser")
    add_pet(client)

    pet_id = get_pet_id(app, "Milo")

    client.post(
        "/observations/add",
        data={
            "pet_id": str(pet_id),
            "observation_date": "2026-12-15",
            "category": "Exercise & Activity",
            "title": "Activity observation",
            "description": "Original description",
        },
    )

    with sqlite3.connect(app.config["DATABASE"]) as connection:
        observation_id = connection.execute(
            """
            SELECT id
            FROM wellness_observations
            WHERE title = ?
            """,
            ("Activity observation",),
        ).fetchone()[0]

    client.post("/logout")
    register_user(client, username="seconduser")

    response = client.post(
        f"/observations/delete/{observation_id}",
        follow_redirects=True,
    )

    assert response.status_code == 200

    with sqlite3.connect(app.config["DATABASE"]) as connection:
        observation = connection.execute(
            "SELECT title FROM wellness_observations WHERE id = ?",
            (observation_id,),
        ).fetchone()

    assert observation == ("Activity observation",)
