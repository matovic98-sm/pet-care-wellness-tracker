import sqlite3

from test_auth import register_user


def add_pet(client, name="Milo"):
    return client.post(
        "/pets/add",
        data={
            "name": name,
            "animal_type": "Dog",
            "sex": "Male",
            "breed": "Beagle",
            "age": "4",
            "weight": "25",
            "weight_unit": "lbs",
            "tracking_categories": [
                "Feeding & Nutrition",
                "Exercise & Activity",
                "Medication & Preventative Care",
                "Cleaning & Hygiene",
                "Supply Tracking",
            ],
        },
        follow_redirects=True,
    )


def get_pet_id(app, name):
    with sqlite3.connect(app.config["DATABASE"]) as connection:
        pet = connection.execute(
            "SELECT id FROM pets WHERE name = ?",
            (name,),
        ).fetchone()

    return pet[0]


def test_user_can_add_pet(app, client):
    register_user(client)

    response = add_pet(client)

    assert response.status_code == 200

    with sqlite3.connect(app.config["DATABASE"]) as connection:
        pet = connection.execute(
            "SELECT name, animal_type, sex, breed FROM pets WHERE name = ?",
            ("Milo",),
        ).fetchone()

    assert pet == ("Milo", "Dog", "Male", "Beagle")


def test_user_can_edit_pet(app, client):
    register_user(client)
    add_pet(client)

    pet_id = get_pet_id(app, "Milo")

    response = client.post(
        f"/pets/edit/{pet_id}",
        data={
            "name": "Milo Updated",
            "animal_type": "Dog",
            "sex": "Male",
            "breed": "Beagle",
            "age": "5",
            "weight": "27",
            "weight_unit": "kg",
            "tracking_categories": [
                "Feeding & Nutrition",
                "Exercise & Activity",
            ],
        },
        follow_redirects=True,
    )

    assert response.status_code == 200

    with sqlite3.connect(app.config["DATABASE"]) as connection:
        pet = connection.execute(
            "SELECT name, age, weight, weight_unit FROM pets WHERE id = ?",
            (pet_id,),
        ).fetchone()

    assert pet == ("Milo Updated", 5.0, 25.0, "lbs")


def test_user_can_delete_pet(app, client):
    register_user(client)
    add_pet(client)

    pet_id = get_pet_id(app, "Milo")

    response = client.post(
        f"/pets/delete/{pet_id}",
        follow_redirects=True,
    )

    assert response.status_code == 200

    with sqlite3.connect(app.config["DATABASE"]) as connection:
        pet = connection.execute(
            "SELECT id FROM pets WHERE id = ?",
            (pet_id,),
        ).fetchone()

    assert pet is None


def test_user_cannot_delete_another_users_pet(app, client):
    register_user(client, username="firstuser")
    add_pet(client)

    pet_id = get_pet_id(app, "Milo")

    client.post("/logout")
    register_user(client, username="seconduser")

    response = client.post(
        f"/pets/delete/{pet_id}",
        follow_redirects=True,
    )

    assert response.status_code == 200

    with sqlite3.connect(app.config["DATABASE"]) as connection:
        pet = connection.execute(
            "SELECT name FROM pets WHERE id = ?",
            (pet_id,),
        ).fetchone()

    assert pet == ("Milo",)


def test_user_cannot_edit_another_users_pet(app, client):
    register_user(client, username="firstuser")
    add_pet(client)

    pet_id = get_pet_id(app, "Milo")

    client.post("/logout")
    register_user(client, username="seconduser")

    response = client.post(
        f"/pets/edit/{pet_id}",
        data={
            "name": "Changed by another user",
            "animal_type": "Dog",
            "sex": "Male",
            "breed": "Beagle",
            "age": "5",
            "weight": "27",
            "weight_unit": "kg",
            "tracking_categories": ["Feeding & Nutrition"],
        },
        follow_redirects=True,
    )

    assert response.status_code == 200

    with sqlite3.connect(app.config["DATABASE"]) as connection:
        pet = connection.execute(
            "SELECT name FROM pets WHERE id = ?",
            (pet_id,),
        ).fetchone()

    assert pet == ("Milo",)
