import json
import sqlite3
from datetime import date

from app.routes import get_next_reminder_date
from test_auth import register_user
from test_pets import add_pet, get_pet_id


def test_user_can_create_one_time_reminder(app, client):
    register_user(client)
    add_pet(client)

    pet_id = get_pet_id(app, "Milo")

    response = client.post(
        "/reminders/add",
        data={
            "pet_id": str(pet_id),
            "title": "Give Milo his medication",
            "description": "Follow the care instructions as needed.",
            "category": "Medication & Preventative Care",
            "due_date": "2026-12-20",
            "due_time": "09:30",
            "recurrence": "none",
        },
        follow_redirects=True,
    )

    assert response.status_code == 200

    with sqlite3.connect(app.config["DATABASE"]) as connection:
        series = connection.execute(
            """
            SELECT pet_id, title, description, category, recurrence
            FROM reminder_series
            """
        ).fetchone()

        occurrence = connection.execute(
            """
            SELECT title, description, category, due_date, due_time, status
            FROM reminder_occurrences
            """
        ).fetchone()

    assert series == (
        pet_id,
        "Give Milo his medication",
        "Follow the care instructions as needed.",
        "Medication & Preventative Care",
        "none",
    )

    assert occurrence == (
        "Give Milo his medication",
        "Follow the care instructions as needed.",
        "Medication & Preventative Care",
        "2026-12-20",
        "09:30",
        "scheduled",
    )

def test_user_can_create_monthly_reminder(app, client):
    register_user(client)
    add_pet(client)

    pet_id = get_pet_id(app, "Milo")

    response = client.post(
        "/reminders/add",
        data={
            "pet_id": str(pet_id),
            "title": "Replace aquarium filter",
            "description": "",
            "category": "Cleaning & Hygiene",
            "due_date": "2026-12-31",
            "due_time": "10:00",
            "recurrence": "monthly",
        },
        follow_redirects=True,
    )

    assert response.status_code == 200

    with sqlite3.connect(app.config["DATABASE"]) as connection:
        series = connection.execute(
            """
            SELECT recurrence, anchor_day
            FROM reminder_series
            """
        ).fetchone()

    assert series == ("monthly", 31)

def test_user_cannot_create_reminder_for_another_users_pet(app, client):
    register_user(client, username="firstuser")
    add_pet(client)

    pet_id = get_pet_id(app, "Milo")

    client.post("/logout")
    register_user(client, username="seconduser")

    response = client.post(
        "/reminders/add",
        data={
            "pet_id": str(pet_id),
            "title": "Give Milo his medication",
            "description": "Follow the care instructions as needed.",
            "category": "Medication & Preventative Care",
            "due_date": "2026-12-20",
            "due_time": "09:30",
            "recurrence": "none",
        },
        follow_redirects=True,
    )

    assert response.status_code == 200

    with sqlite3.connect(app.config["DATABASE"]) as connection:
        series_count = connection.execute(
            "SELECT COUNT(*) FROM reminder_series"
        ).fetchone()[0]

        occurrence_count = connection.execute(
            "SELECT COUNT(*) FROM reminder_occurrences"
        ).fetchone()[0]

    assert series_count == 0
    assert occurrence_count == 0

def test_reminder_requires_all_required_fields(app, client):
    register_user(client)
    add_pet(client)

    pet_id = get_pet_id(app, "Milo")

    response = client.post(
        "/reminders/add",
        data={
            "pet_id": str(pet_id),
            "title": "",
            "description": "",
            "category": "Medication & Preventative Care",
            "due_date": "2026-12-20",
            "due_time": "09:30",
            "recurrence": "none",
        },
        follow_redirects=True,
    )

    assert response.status_code == 200

    with sqlite3.connect(app.config["DATABASE"]) as connection:
        series_count = connection.execute(
            "SELECT COUNT(*) FROM reminder_series"
        ).fetchone()[0]

    assert series_count == 0

def test_reminder_rejects_invalid_recurrence(app, client):
    register_user(client)
    add_pet(client)

    pet_id = get_pet_id(app, "Milo")

    response = client.post(
        "/reminders/add",
        data={
            "pet_id": str(pet_id),
            "title": "Give Milo his medication",
            "description": "Follow the care instructions as needed.",
            "category": "Medication & Preventative Care",
            "due_date": "2026-12-20",
            "due_time": "09:30",
            "recurrence": "yearly",
        },
        follow_redirects=True,
    )

    assert response.status_code == 200

    with sqlite3.connect(app.config["DATABASE"]) as connection:
        series_count = connection.execute(
            "SELECT COUNT(*) FROM reminder_series"
        ).fetchone()[0]

    assert series_count == 0

def test_daily_reminder_date_advances_one_day():
    result = get_next_reminder_date(
        date(2026, 12, 16),
        "daily",
    )

    assert result == date(2026, 12, 17)


def test_weekly_reminder_date_advances_seven_days():
    result = get_next_reminder_date(
        date(2026, 12, 16),
        "weekly",
    )

    assert result == date(2026, 12, 23)


def test_monthly_reminder_uses_last_day_of_shorter_month():
    result = get_next_reminder_date(
        date(2027, 1, 31),
        "monthly",
        anchor_day=31,
    )

    assert result == date(2027, 2, 28)


def test_monthly_reminder_returns_to_original_day():
    result = get_next_reminder_date(
        date(2027, 2, 28),
        "monthly",
        anchor_day=31,
    )

    assert result == date(2027, 3, 31)

def test_completing_one_time_reminder_preserves_history(app, client):
    register_user(client)
    add_pet(client)

    pet_id = get_pet_id(app, "Milo")

    client.post(
        "/reminders/add",
        data={
            "pet_id": str(pet_id),
            "title": "Give Milo his medication",
            "description": "Follow the care instructions as needed.",
            "category": "Medication & Preventative Care",
            "due_date": "2026-12-20",
            "due_time": "09:30",
            "recurrence": "none",
        },
    )

    with sqlite3.connect(app.config["DATABASE"]) as connection:
        occurrence_id = connection.execute(
            "SELECT id FROM reminder_occurrences"
        ).fetchone()[0]

    response = client.post(
        f"/reminders/{occurrence_id}/complete",
        follow_redirects=True,
    )

    assert response.status_code == 200

    with sqlite3.connect(app.config["DATABASE"]) as connection:
        occurrences = connection.execute(
            """
            SELECT status, completed_at
            FROM reminder_occurrences
            """
        ).fetchall()

    assert len(occurrences) == 1
    assert occurrences[0][0] == "completed"
    assert occurrences[0][1] is not None

def test_completing_recurring_reminder_creates_next_occurrence(app, client):
    register_user(client)
    add_pet(client)

    pet_id = get_pet_id(app, "Milo")

    client.post(
        "/reminders/add",
        data={
            "pet_id": str(pet_id),
            "title": "Give Milo his medication",
            "description": "Follow the care instructions as needed.",
            "category": "Medication & Preventative Care",
            "due_date": "2026-12-20",
            "due_time": "09:30",
            "recurrence": "daily",
        },
    )

    with sqlite3.connect(app.config["DATABASE"]) as connection:
        occurrence_id = connection.execute(
            "SELECT id FROM reminder_occurrences"
        ).fetchone()[0]

    response = client.post(
        f"/reminders/{occurrence_id}/complete",
        follow_redirects=True,
    )

    assert response.status_code == 200

    with sqlite3.connect(app.config["DATABASE"]) as connection:
        occurrences = connection.execute(
            """
            SELECT title, description, category, due_date, due_time,
                   status, completed_at
            FROM reminder_occurrences
            ORDER BY due_date
            """
        ).fetchall()

    assert len(occurrences) > 2

    assert occurrences[0][3] == "2026-12-20"
    assert occurrences[0][5] == "completed"

    assert occurrences[1][3] == "2026-12-21"
    assert occurrences[1][5] == "scheduled"

    assert occurrences[0] == (
        "Give Milo his medication",
        "Follow the care instructions as needed.",
        "Medication & Preventative Care",
        "2026-12-20",
        "09:30",
        "completed",
        occurrences[0][6],
    )
    assert occurrences[0][5] is not None

    assert occurrences[1] == (
        "Give Milo his medication",
        "Follow the care instructions as needed.",
        "Medication & Preventative Care",
        "2026-12-21",
        "09:30",
        "scheduled",
        None,
    )

def test_completing_same_recurring_occurrence_twice_does_not_duplicate(
    app, client
):
    register_user(client)
    add_pet(client)

    pet_id = get_pet_id(app, "Milo")

    client.post(
        "/reminders/add",
        data={
            "pet_id": str(pet_id),
            "title": "Give Milo his medication",
            "description": "Follow the care instructions as needed.",
            "category": "Medication & Preventative Care",
            "due_date": "2026-12-20",
            "due_time": "09:30",
            "recurrence": "daily",
        },
    )

    with sqlite3.connect(app.config["DATABASE"]) as connection:
        occurrence_id = connection.execute(
            "SELECT id FROM reminder_occurrences"
        ).fetchone()[0]

    client.post(f"/reminders/{occurrence_id}/complete")
    client.post(f"/reminders/{occurrence_id}/complete")

    with sqlite3.connect(app.config["DATABASE"]) as connection:
        occurrences = connection.execute(
            "SELECT status, due_date FROM reminder_occurrences"
        ).fetchall()

    assert len(occurrences) == 1
    assert occurrences[0] == ("completed", "2026-12-20")


def test_user_cannot_complete_another_users_reminder(app, client):
    register_user(client, username="firstuser")
    add_pet(client)

    pet_id = get_pet_id(app, "Milo")

    client.post(
        "/reminders/add",
        data={
            "pet_id": str(pet_id),
            "title": "Give Milo his medication",
            "description": "Follow the care instructions as needed.",
            "category": "Medication & Preventative Care",
            "due_date": "2026-12-20",
            "due_time": "09:30",
            "recurrence": "daily",
        },
    )

    with sqlite3.connect(app.config["DATABASE"]) as connection:
        occurrence_id = connection.execute(
            "SELECT id FROM reminder_occurrences"
        ).fetchone()[0]

    client.post("/logout")
    register_user(client, username="seconduser")

    response = client.post(
        f"/reminders/{occurrence_id}/complete",
        follow_redirects=True,
    )

    assert response.status_code == 200

    with sqlite3.connect(app.config["DATABASE"]) as connection:
        occurrences = connection.execute(
            """
            SELECT status, completed_at
            FROM reminder_occurrences
            """
        ).fetchall()

    assert len(occurrences) == 1
    assert occurrences[0][0] == "scheduled"
    assert occurrences[0][1] is None

def test_completing_monthly_reminder_uses_original_day(app, client):
    register_user(client)
    add_pet(client)

    pet_id = get_pet_id(app, "Milo")

    client.post(
        "/reminders/add",
        data={
            "pet_id": str(pet_id),
            "title": "Replace aquarium filter",
            "description": "",
            "category": "Cleaning & Hygiene",
            "due_date": "2027-01-31",
            "due_time": "10:00",
            "recurrence": "monthly",
        },
    )

    with sqlite3.connect(app.config["DATABASE"]) as connection:
        occurrence_id = connection.execute(
            "SELECT id FROM reminder_occurrences"
        ).fetchone()[0]

    response = client.post(
        f"/reminders/{occurrence_id}/complete",
        follow_redirects=True,
    )

    assert response.status_code == 200

    with sqlite3.connect(app.config["DATABASE"]) as connection:
        occurrences = connection.execute(
            """
            SELECT due_date, status
            FROM reminder_occurrences
            ORDER BY due_date
            """
        ).fetchall()

    assert occurrences[0] == ("2027-01-31", "completed")
    assert occurrences[1] == ("2027-02-28", "scheduled")
    assert ("2027-03-31", "scheduled") in occurrences

def test_deleting_pet_also_deletes_reminders(app, client):
    register_user(client)
    add_pet(client)

    pet_id = get_pet_id(app, "Milo")

    client.post(
        "/reminders/add",
        data={
            "pet_id": str(pet_id),
            "title": "Give Milo his medication",
            "description": "Follow the care instructions as needed.",
            "category": "Medication & Preventative Care",
            "due_date": "2026-12-20",
            "due_time": "09:30",
            "recurrence": "daily",
        },
    )

    with sqlite3.connect(app.config["DATABASE"]) as connection:
        connection.execute("PRAGMA foreign_keys = ON")

        series_before = connection.execute(
            "SELECT COUNT(*) FROM reminder_series"
        ).fetchone()[0]

        occurrences_before = connection.execute(
            "SELECT COUNT(*) FROM reminder_occurrences"
        ).fetchone()[0]

    assert series_before == 1
    assert occurrences_before == 1

    response = client.post(
        f"/pets/delete/{pet_id}",
        follow_redirects=True,
    )

    assert response.status_code == 200

    with sqlite3.connect(app.config["DATABASE"]) as connection:
        series_after = connection.execute(
            "SELECT COUNT(*) FROM reminder_series"
        ).fetchone()[0]

        occurrences_after = connection.execute(
            "SELECT COUNT(*) FROM reminder_occurrences"
        ).fetchone()[0]

    assert series_after == 0
    assert occurrences_after == 0

def test_calendar_displays_users_reminders(app, client):
    register_user(client)
    add_pet(client)

    pet_id = get_pet_id(app, "Milo")

    client.post(
        "/reminders/add",
        data={
            "pet_id": str(pet_id),
            "title": "Replace Milo's water",
            "description": "",
            "category": "Supply Tracking",
            "due_date": "2026-12-20",
            "due_time": "09:30",
            "recurrence": "none",
        },
    )

    response = client.get("/calendar")

    assert response.status_code == 200

    events = json.loads(
        response.data.split(
            b'<script id="calendar-events" type="application/json">',
            1
        )[1].split(b"</script>", 1)[0]
    )

    assert any(
        event["title"] == "Replace Milo's water"
        for event in events
    )

def test_calendar_does_not_display_another_users_reminders(app, client):
    register_user(client, username="firstuser")
    add_pet(client)

    pet_id = get_pet_id(app, "Milo")

    client.post(
        "/reminders/add",
        data={
            "pet_id": str(pet_id),
            "title": "First user's private reminder",
            "description": "",
            "category": "Supply Tracking",
            "due_date": "2026-12-20",
            "due_time": "09:30",
            "recurrence": "none",
        },
    )

    client.post("/logout")
    register_user(client, username="seconduser")

    response = client.get("/calendar")

    assert response.status_code == 200

    events = json.loads(
        response.data.split(
            b'<script id="calendar-events" type="application/json">',
            1
        )[1].split(b"</script>", 1)[0]
    )

    assert not any(
        event["title"] == "First user's private reminder"
        for event in events
    )
    
def test_user_can_edit_only_one_reminder_occurrence(app, client):
    register_user(client)
    add_pet(client)

    pet_id = get_pet_id(app, "Milo")

    client.post(
        "/reminders/add",
        data={
            "pet_id": str(pet_id),
            "title": "Give Milo his medication",
            "description": "Original description",
            "category": "Medication & Preventative Care",
            "due_date": "2026-12-20",
            "due_time": "09:30",
            "recurrence": "daily",
        },
    )

    with sqlite3.connect(app.config["DATABASE"]) as connection:
        connection.row_factory = sqlite3.Row

        reminder = connection.execute(
            """
            SELECT id, series_id
            FROM reminder_occurrences
            WHERE due_date = '2026-12-20'
            """
        ).fetchone()

        occurrence_id = reminder["id"]
        series_id = reminder["series_id"]

    response = client.post(
        f"/reminders/{occurrence_id}/edit",
        data={
            "title": "Updated reminder",
            "description": "Updated description",
            "category": "Medication & Preventative Care",
            "due_date": "2026-12-22",
            "due_time": "10:30",
            "edit_scope_choice": "this",
        },
    )

    assert response.status_code == 302

    with sqlite3.connect(app.config["DATABASE"]) as connection:
        connection.row_factory = sqlite3.Row

        occurrence = connection.execute(
            """
            SELECT title, description, due_date, due_time
            FROM reminder_occurrences
            WHERE id = ?
            """,
            (occurrence_id,),
        ).fetchone()

        series = connection.execute(
            """
            SELECT title, description, category, recurrence
            FROM reminder_series
            WHERE id = ?
            """,
            (series_id,),
        ).fetchone()

    assert occurrence["title"] == "Updated reminder"
    assert occurrence["description"] == "Updated description"
    assert occurrence["due_date"] == "2026-12-22"
    assert occurrence["due_time"] == "10:30"

    assert series["title"] == "Give Milo his medication"
    assert series["description"] == "Original description"
    assert series["category"] == "Medication & Preventative Care"
    assert series["recurrence"] == "daily"

def test_user_can_edit_this_and_following_reminder_occurrences(app, client):
    register_user(client)
    add_pet(client)

    pet_id = get_pet_id(app, "Milo")

    client.post(
        "/reminders/add",
        data={
            "pet_id": str(pet_id),
            "title": "Give Milo his medication",
            "description": "Original description",
            "category": "Medication & Preventative Care",
            "due_date": "2026-12-20",
            "due_time": "09:30",
            "recurrence": "daily",
        },
    )

    with sqlite3.connect(app.config["DATABASE"]) as connection:
        connection.row_factory = sqlite3.Row

        reminder = connection.execute(
            """
            SELECT id, series_id
            FROM reminder_occurrences
            WHERE due_date = '2026-12-20'
            """
        ).fetchone()

        occurrence_id = reminder["id"]
        series_id = reminder["series_id"]

        connection.execute(
            """
            INSERT INTO reminder_occurrences (
                series_id, title, description, category,
                due_date, due_time, status, completed_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                series_id,
                "Give Milo his medication",
                "Original description",
                "Medication & Preventative Care",
                "2026-12-19",
                "09:30",
                "completed",
                "2026-12-19T09:30:00",
            ),
        )

        connection.execute(
            """
            INSERT INTO reminder_occurrences (
                series_id, title, description, category,
                due_date, due_time, status
            )
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                series_id,
                "Give Milo his medication",
                "Original description",
                "Medication & Preventative Care",
                "2026-12-21",
                "09:30",
                "scheduled",
            ),
        )

    response = client.post(
        f"/reminders/{occurrence_id}/edit",
        data={
            "title": "Updated reminder",
            "description": "Updated description",
            "category": "Medication & Preventative Care",
            "due_date": "2026-12-22",
            "due_time": "10:30",
            "edit_scope_choice": "following",
        },
    )

    assert response.status_code == 302

    with sqlite3.connect(app.config["DATABASE"]) as connection:
        connection.row_factory = sqlite3.Row

        occurrences = connection.execute(
            """
            SELECT title, description, due_date, due_time, status
            FROM reminder_occurrences
            WHERE series_id = ?
            ORDER BY due_date
            """,
            (series_id,),
        ).fetchall()

        series = connection.execute(
            """
            SELECT title, description, category, recurrence
            FROM reminder_series
            WHERE id = ?
            """,
            (series_id,),
        ).fetchone()

    completed = occurrences[0]
    selected = occurrences[1]
    following = occurrences[2]

    assert completed["title"] == "Give Milo his medication"
    assert completed["description"] == "Original description"
    assert completed["due_date"] == "2026-12-19"
    assert completed["due_time"] == "09:30"
    assert completed["status"] == "completed"

    for occurrence in (selected, following):
        assert occurrence["title"] == "Updated reminder"
        assert occurrence["description"] == "Updated description"
        assert occurrence["due_time"] == "10:30"
        assert occurrence["status"] == "scheduled"

    assert selected["due_date"] == "2026-12-22"
    assert following["due_date"] == "2026-12-23"

    assert series["title"] == "Updated reminder"
    assert series["description"] == "Updated description"
    assert series["category"] == "Medication & Preventative Care"
    assert series["recurrence"] == "daily"

def test_editing_monthly_reminder_preserves_original_anchor_day(app, client):
    register_user(client)
    add_pet(client)

    pet_id = get_pet_id(app, "Milo")

    client.post(
        "/reminders/add",
        data={
            "pet_id": str(pet_id),
            "title": "Monthly medication",
            "description": "Original description",
            "category": "Medication & Preventative Care",
            "due_date": "2027-01-31",
            "due_time": "09:30",
            "recurrence": "monthly",
        },
    )

    with sqlite3.connect(app.config["DATABASE"]) as connection:
        connection.row_factory = sqlite3.Row

        reminder = connection.execute(
            """
            SELECT id, series_id
            FROM reminder_occurrences
            WHERE due_date = '2027-01-31'
            """
        ).fetchone()

        occurrence_id = reminder["id"]
        series_id = reminder["series_id"]

        connection.execute(
            """
            INSERT INTO reminder_occurrences (
                series_id, title, description, category,
                due_date, due_time, status
            )
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                series_id,
                "Monthly medication",
                "Original description",
                "Medication & Preventative Care",
                "2027-02-28",
                "09:30",
                "scheduled",
            ),
        )

        connection.execute(
            """
            INSERT INTO reminder_occurrences (
                series_id, title, description, category,
                due_date, due_time, status
            )
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                series_id,
                "Monthly medication",
                "Original description",
                "Medication & Preventative Care",
                "2027-03-31",
                "09:30",
                "scheduled",
            ),
        )

    with sqlite3.connect(app.config["DATABASE"]) as connection:
        february = connection.execute(
            """
            SELECT id
            FROM reminder_occurrences
            WHERE series_id = ? AND due_date = '2027-02-28'
            """,
            (series_id,),
        ).fetchone()

    february_id = february[0]

    response = client.post(
        f"/reminders/{february_id}/edit",
        data={
            "title": "Updated monthly medication",
            "description": "Updated description",
            "category": "Medication & Preventative Care",
            "due_date": "2027-02-28",
            "due_time": "10:30",
            "edit_scope_choice": "following",
        },
    )

    assert response.status_code == 302

    with sqlite3.connect(app.config["DATABASE"]) as connection:
        connection.row_factory = sqlite3.Row

        series = connection.execute(
            """
            SELECT anchor_day
            FROM reminder_series
            WHERE id = ?
            """,
            (series_id,),
        ).fetchone()

        march = connection.execute(
            """
            SELECT due_date
            FROM reminder_occurrences
            WHERE series_id = ? AND due_date >= '2027-03-01'
            ORDER BY due_date
            LIMIT 1
            """,
            (series_id,),
        ).fetchone()

    assert series["anchor_day"] == 31
    assert march["due_date"] == "2027-03-31"