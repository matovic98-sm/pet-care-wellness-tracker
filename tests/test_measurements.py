import json
import sqlite3

from test_auth import register_user
from test_pets import add_pet, get_pet_id


def create_measurement(client, name, measurement_type, unit=""):
    categories = [
        "Feeding & Nutrition",
        "Exercise & Activity",
        "Environment & Water Conditions",
        "Supplies & Product Tracking",
        "Medication & Preventative Care",
        "Behavior & Enrichment",
        "Weight & Measurements",
        "Grooming & Hygiene",
        "Cleaning & Habitat Maintenance",
        "Veterinary Care",
        "Custom Category",
    ]

    return client.post(
        "/measurements/add",
        data={
            "name": name,
            "measurement_type": measurement_type,
            "unit": unit,
            "return_to": "activity",
            "record_types": ["activity", "observation"],
            "activity_categories": categories,
            "observation_categories": categories,
        },
        follow_redirects=True,
    )


def test_user_can_create_numeric_measurement(app, client):
    register_user(client)

    response = create_measurement(
        client,
        name="Weight",
        measurement_type="numeric",
        unit="lbs",
    )

    assert response.status_code == 200

    with sqlite3.connect(app.config["DATABASE"]) as connection:
        definition = connection.execute(
            """
            SELECT d.name, d.availability,
                   v.measurement_type, v.unit, v.version_number
            FROM measurement_definitions d
            JOIN measurement_definition_versions v
                ON d.id = v.definition_id
            """
        ).fetchone()

    assert definition == ("Weight", "both", "numeric", "lbs", 1)


def test_user_can_create_rating_measurement(app, client):
    register_user(client)

    response = create_measurement(
        client,
        name="Mood",
        measurement_type="rating",
    )

    assert response.status_code == 200

    with sqlite3.connect(app.config["DATABASE"]) as connection:
        definition = connection.execute(
            """
            SELECT d.name, v.measurement_type, v.unit,
                   v.rating_labels, v.version_number
            FROM measurement_definitions d
            JOIN measurement_definition_versions v
                ON d.id = v.definition_id
            """
        ).fetchone()

    assert definition is not None
    assert definition[0] == "Mood"
    assert definition[1] == "rating"
    assert definition[2] is None
    assert json.loads(definition[3]) == [
        "Very low",
        "Low",
        "Moderate",
        "High",
        "Very high",
    ]
    assert definition[4] == 1


def test_measurement_rejects_empty_name(client):
    register_user(client)

    response = create_measurement(
        client,
        name="",
        measurement_type="numeric",
        unit="lbs",
    )

    assert b"Please enter a measurement name" in response.data


def test_measurement_rejects_invalid_type(client):
    register_user(client)

    response = create_measurement(
        client,
        name="Weight",
        measurement_type="invalid",
    )

    assert b"Please select a valid measurement type." in response.data


def test_measurement_rejects_duplicate_name(app, client):
    register_user(client)

    create_measurement(
        client,
        name="Weight",
        measurement_type="numeric",
        unit="lbs",
    )

    response = create_measurement(
        client,
        name="weight",
        measurement_type="numeric",
        unit="kg",
    )

    assert b"You already have a measurement with that name." in response.data

    with sqlite3.connect(app.config["DATABASE"]) as connection:
        count = connection.execute(
            "SELECT COUNT(*) FROM measurement_definitions"
        ).fetchone()[0]

    assert count == 1


def test_user_can_add_numeric_measurement_to_care_activity(app, client):
    register_user(client)
    add_pet(client)

    pet_id = get_pet_id(app, "Milo")

    create_measurement(
        client,
        name="Food Amount",
        measurement_type="numeric",
        unit="cups",
    )

    with sqlite3.connect(app.config["DATABASE"]) as connection:
        version_id = connection.execute(
            """
            SELECT v.id
            FROM measurement_definition_versions v
            JOIN measurement_definitions d ON d.id = v.definition_id
            WHERE d.name = ?
            """,
            ("Food Amount",),
        ).fetchone()[0]

    response = client.post(
        "/activities/add",
        data={
            "pet_id": str(pet_id),
            "title": "Morning feeding",
            "activity_type": "Feeding & Nutrition",
            "activity_date": "2026-12-19",
            "notes": "Test measurement",
            "is_important": "0",
            "measurement_version_id[]": str(version_id),
            "measurement_value[]": "1.5",
            "measurement_label[]": "Breakfast",
        },
        follow_redirects=True,
    )

    assert response.status_code == 200

    with sqlite3.connect(app.config["DATABASE"]) as connection:
        measurement = connection.execute(
            """
            SELECT measurement_name, measurement_type,
                   numeric_value, unit, measurement_label
            FROM activity_measurements
            """
        ).fetchone()

    assert measurement == (
        "Food Amount",
        "numeric",
        1.5,
        "cups",
        "Breakfast",
    )


def test_user_can_add_rating_measurement_to_observation(app, client):
    register_user(client)
    add_pet(client)

    pet_id = get_pet_id(app, "Milo")

    create_measurement(
        client,
        name="Mood",
        measurement_type="rating",
    )

    with sqlite3.connect(app.config["DATABASE"]) as connection:
        version_id = connection.execute(
            """
            SELECT v.id
            FROM measurement_definition_versions v
            JOIN measurement_definitions d ON d.id = v.definition_id
            WHERE d.name = ?
            """,
            ("Mood",),
        ).fetchone()[0]

    response = client.post(
        "/observations/add",
        data={
            "pet_id": str(pet_id),
            "observation_date": "2026-12-19",
            "category": "Exercise & Activity",
            "title": "Mood check",
            "description": "Milo seemed happy today.",
            "is_important": "0",
            "measurement_version_id[]": str(version_id),
            "measurement_value[]": "4",
            "measurement_label[]": "Afternoon",
        },
        follow_redirects=True,
    )

    assert response.status_code == 200

    with sqlite3.connect(app.config["DATABASE"]) as connection:
        measurement = connection.execute(
            """
            SELECT om.measurement_name, om.measurement_type,
                   om.rating_value, om.unit, om.measurement_label
            FROM observation_measurements om
            JOIN wellness_observations wo
                ON om.observation_id = wo.id
            WHERE wo.title = ?
            """,
            ("Mood check",),
        ).fetchone()

    assert measurement == (
        "Mood",
        "rating",
        4,
        None,
        "Afternoon",
    )


def test_user_can_add_numeric_measurement_to_observation(app, client):
    register_user(client)
    add_pet(client)

    pet_id = get_pet_id(app, "Milo")

    with sqlite3.connect(app.config["DATABASE"]) as connection:
        version_id = connection.execute(
            """
            SELECT v.id
            FROM measurement_definition_versions v
            JOIN measurement_definitions d ON d.id = v.definition_id
            WHERE d.name = ?
            """,
            ("Weight",),
        ).fetchone()[0]

    response = client.post(
        "/observations/add",
        data={
            "pet_id": str(pet_id),
            "observation_date": "2026-12-19",
            "category": "Weight & Measurements",
            "title": "Weight check",
            "description": "Recorded Milo's weight.",
            "is_important": "0",
            "measurement_version_id[]": str(version_id),
            "measurement_value[]": "26.5",
            "measurement_label[]": "",
        },
        follow_redirects=True,
    )

    assert response.status_code == 200

    with sqlite3.connect(app.config["DATABASE"]) as connection:
        measurement = connection.execute(
            """
            SELECT om.measurement_name, om.measurement_type,
                   om.numeric_value, om.unit
            FROM observation_measurements om
            JOIN wellness_observations wo
                ON om.observation_id = wo.id
            WHERE wo.title = ?
            """,
            ("Weight check",),
        ).fetchone()

    assert measurement == ("Weight", "numeric", 26.5, "lbs")


def test_user_can_add_rating_measurement_to_care_activity(app, client):
    register_user(client)
    add_pet(client)
    pet_id = get_pet_id(app, "Milo")

    create_measurement(client, name="Energy", measurement_type="rating")

    with sqlite3.connect(app.config["DATABASE"]) as connection:
        version_id = connection.execute(
            """
            SELECT v.id
            FROM measurement_definition_versions v
            JOIN measurement_definitions d ON d.id = v.definition_id
            WHERE d.name = ?
            """,
            ("Energy",),
        ).fetchone()[0]

    response = client.post(
        "/activities/add",
        data={
            "pet_id": str(pet_id),
            "title": "Energy check",
            "activity_type": "Exercise & Activity",
            "activity_date": "2026-12-19",
            "notes": "Recorded Milo's energy level.",
            "is_important": "0",
            "measurement_version_id[]": str(version_id),
            "measurement_value[]": "4",
            "measurement_label[]": "Afternoon",
        },
        follow_redirects=True,
    )

    assert response.status_code == 200

    with sqlite3.connect(app.config["DATABASE"]) as connection:
        measurement = connection.execute(
            """
            SELECT measurement_name, measurement_type,
                   rating_value, measurement_label
            FROM activity_measurements
            """
        ).fetchone()

    assert measurement == ("Energy", "rating", 4, "Afternoon")


def test_user_can_add_rating_measurement_to_care_activity_effort(app, client):
    register_user(client)
    add_pet(client)
    pet_id = get_pet_id(app, "Milo")
    create_measurement(client, name="Effort", measurement_type="rating")

    with sqlite3.connect(app.config["DATABASE"]) as connection:
        version_id = connection.execute(
            """
            SELECT v.id
            FROM measurement_definition_versions v
            JOIN measurement_definitions d ON d.id = v.definition_id
            WHERE d.name = ?
            """,
            ("Effort",),
        ).fetchone()[0]

    response = client.post(
        "/activities/add",
        data={
            "pet_id": str(pet_id),
            "title": "Walk",
            "activity_type": "Exercise & Activity",
            "activity_date": "2026-12-19",
            "notes": "Completed a walk.",
            "is_important": "0",
            "measurement_version_id[]": str(version_id),
            "measurement_value[]": "4",
            "measurement_label[]": "Evening",
        },
        follow_redirects=True,
    )

    assert response.status_code == 200

    with sqlite3.connect(app.config["DATABASE"]) as connection:
        measurement = connection.execute(
            """
            SELECT measurement_name, measurement_type,
                   rating_value, measurement_label
            FROM activity_measurements
            """
        ).fetchone()

    assert measurement == ("Effort", "rating", 4, "Evening")


def test_users_cannot_access_other_users_measurements(app, client):
    register_user(client, username="user1")
    create_measurement(
        client, name="Private Measurement",
        measurement_type="numeric", unit="lbs"
    )

    client.get("/logout")
    register_user(client, username="user2")
    add_pet(client)

    response = client.get("/activities/add")

    assert response.status_code == 200
    assert b"Private Measurement" not in response.data


def test_users_cannot_use_other_users_measurement_definition(app, client):
    register_user(client, username="user1")
    add_pet(client)

    create_measurement(
        client, name="Private Measurement",
        measurement_type="numeric", unit="lbs"
    )

    with sqlite3.connect(app.config["DATABASE"]) as connection:
        version_id = connection.execute(
            """
            SELECT v.id
            FROM measurement_definition_versions v
            JOIN measurement_definitions d ON d.id = v.definition_id
            WHERE d.name = ? AND d.user_id = ?
            """,
            ("Private Measurement", 1),
        ).fetchone()[0]

    client.get("/logout")
    register_user(client, username="user2")
    add_pet(client)
    pet_id = get_pet_id(app, "Milo")

    response = client.post(
        "/activities/add",
        data={
            "pet_id": str(pet_id),
            "title": "Feeding",
            "activity_type": "Feeding & Nutrition",
            "activity_date": "2026-12-19",
            "notes": "",
            "is_important": "0",
            "measurement_version_id[]": str(version_id),
            "measurement_value[]": "25",
            "measurement_label[]": "",
        },
        follow_redirects=True,
    )

    assert response.status_code == 200

    with sqlite3.connect(app.config["DATABASE"]) as connection:
        activity_count = connection.execute(
            "SELECT COUNT(*) FROM care_activities"
        ).fetchone()[0]

    assert activity_count == 0


def test_deleting_activity_preserves_definition_and_removes_measurement(
    app, client
):
    register_user(client)
    add_pet(client)
    pet_id = get_pet_id(app, "Milo")

    create_measurement(
        client, name="Food Amount", measurement_type="numeric", unit="cups"
    )

    with sqlite3.connect(app.config["DATABASE"]) as connection:
        version_id = connection.execute(
            """
            SELECT v.id
            FROM measurement_definition_versions v
            JOIN measurement_definitions d ON d.id = v.definition_id
            WHERE d.name = ?
            """,
            ("Food Amount",),
        ).fetchone()[0]

    client.post(
        "/activities/add",
        data={
            "pet_id": str(pet_id),
            "title": "Breakfast",
            "activity_type": "Feeding & Nutrition",
            "activity_date": "2026-12-19",
            "notes": "",
            "is_important": "0",
            "measurement_version_id[]": str(version_id),
            "measurement_value[]": "1.5",
            "measurement_label[]": "",
        },
        follow_redirects=True,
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
        measurement_count = connection.execute(
            "SELECT COUNT(*) FROM activity_measurements"
        ).fetchone()[0]
        definition_count = connection.execute(
            "SELECT COUNT(*) FROM measurement_definitions WHERE name = ?",
            ("Food Amount",),
        ).fetchone()[0]

    assert measurement_count == 0
    assert definition_count == 1


def test_deleting_observation_preserves_definition_and_removes_measurement(
    app, client
):
    register_user(client)
    add_pet(client)
    pet_id = get_pet_id(app, "Milo")

    create_measurement(
        client, name="Mood", measurement_type="rating"
    )

    with sqlite3.connect(app.config["DATABASE"]) as connection:
        version_id = connection.execute(
            """
            SELECT v.id
            FROM measurement_definition_versions v
            JOIN measurement_definitions d ON d.id = v.definition_id
            WHERE d.name = ?
            """,
            ("Mood",),
        ).fetchone()[0]

    client.post(
        "/observations/add",
        data={
            "pet_id": str(pet_id),
            "observation_date": "2026-12-19",
            "category": "Exercise & Activity",
            "title": "Mood check",
            "description": "Milo seemed happy.",
            "is_important": "0",
            "measurement_version_id[]": str(version_id),
            "measurement_value[]": "4",
            "measurement_label[]": "",
        },
        follow_redirects=True,
    )

    with sqlite3.connect(app.config["DATABASE"]) as connection:
        observation_id = connection.execute(
            """
            SELECT id
            FROM wellness_observations
            WHERE title = ?
            """,
            ("Mood check",),
        ).fetchone()[0]

    response = client.post(
        f"/observations/delete/{observation_id}",
        follow_redirects=True,
    )

    assert response.status_code == 200

    with sqlite3.connect(app.config["DATABASE"]) as connection:
        measurement_count = connection.execute(
            "SELECT COUNT(*) FROM observation_measurements"
        ).fetchone()[0]
        definition_count = connection.execute(
            "SELECT COUNT(*) FROM measurement_definitions WHERE name = ?",
            ("Mood",),
        ).fetchone()[0]

    assert measurement_count == 1
    assert definition_count == 1
