import sqlite3
from flask import current_app, g

def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(
            current_app.config["DATABASE"]
        )
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys = ON")

    return g.db

def close_db(e=None):
    db = g.pop("db", None)

    if db is not None:
        db.close()

def init_db():
    db = get_db()

    db.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL UNIQUE,
            password_hash TEXT NOT NULL,
            recovery_question TEXT,
            recovery_answer_hash TEXT
        )
    """)

    user_columns = [
        row["name"] for row in
        db.execute("PRAGMA table_info(users)").fetchall()
    ]

    if "recovery_question" not in user_columns:
        db.execute(
            "ALTER TABLE users ADD COLUMN recovery_question TEXT"
        )

    if "recovery_answer_hash" not in user_columns:
        db.execute(
            "ALTER TABLE users ADD COLUMN recovery_answer_hash TEXT"
        )

    db.execute("""
        CREATE TABLE IF NOT EXISTS pets (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            name TEXT NOT NULL,
            animal_type TEXT NOT NULL,
            breed TEXT,
            age REAL,
            weight REAL,
            weight_unit TEXT DEFAULT 'lbs',
            FOREIGN KEY (user_id) REFERENCES users (id)
                ON DELETE CASCADE
        )
    """)

    # Add user_id to existing databases if it does not exist.
    pet_columns = [
        row["name"] for row in
        db.execute("PRAGMA table_info(pets)").fetchall()
    ]

    if "user_id" not in pet_columns:
        db.execute("ALTER TABLE pets ADD COLUMN user_id INTEGER")

    if "photo_filename" not in pet_columns:
        db.execute("ALTER TABLE pets ADD COLUMN photo_filename TEXT")

    if "photo_position" not in pet_columns:
        db.execute(
        "ALTER TABLE pets ADD COLUMN photo_position TEXT DEFAULT '50% 50%'"
        )

    if "sex" not in pet_columns:
        db.execute(
        "ALTER TABLE pets ADD COLUMN sex TEXT DEFAULT 'Unknown'"
        )
    

    db.execute("""
        CREATE TABLE IF NOT EXISTS pet_tracking_categories (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            pet_id INTEGER NOT NULL,
            category_name TEXT NOT NULL,
            is_custom INTEGER NOT NULL DEFAULT 0,
            FOREIGN KEY (pet_id) REFERENCES pets (id)
                ON DELETE CASCADE,
            UNIQUE (pet_id, category_name)
        )
    """)

    db.execute("""
        CREATE TABLE IF NOT EXISTS care_activities (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            pet_id INTEGER NOT NULL,
            activity_type TEXT NOT NULL,
            activity_date TEXT NOT NULL,
            notes TEXT,
            is_important INTEGER NOT NULL DEFAULT 0,
            FOREIGN KEY (pet_id) REFERENCES pets (id)
                ON DELETE CASCADE
        )
    """)

    db.execute("""
        CREATE TABLE IF NOT EXISTS wellness_observations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            pet_id INTEGER NOT NULL,
            observation_date TEXT NOT NULL,
            category TEXT NOT NULL,
            description TEXT NOT NULL,
            is_important INTEGER NOT NULL DEFAULT 0,
            FOREIGN KEY (pet_id) REFERENCES pets (id)
                ON DELETE CASCADE
        )
    """)

    care_columns = [
        column["name"]
        for column in db.execute(
            "PRAGMA table_info(care_activities)"
        ).fetchall()
    ]

    if "is_important" not in care_columns:
        db.execute("""
            ALTER TABLE care_activities
            ADD COLUMN is_important INTEGER NOT NULL DEFAULT 0
        """)

    if "title" not in care_columns:
        db.execute("""
            ALTER TABLE care_activities
            ADD COLUMN title TEXT NOT NULL DEFAULT ''
        """)

    observation_columns = [
        column["name"]
        for column in db.execute(
            "PRAGMA table_info(wellness_observations)"
        ).fetchall()
    ]

    if "is_important" not in observation_columns:
        db.execute("""
            ALTER TABLE wellness_observations
            ADD COLUMN is_important INTEGER NOT NULL DEFAULT 0
        """)

    if "title" not in observation_columns:
        db.execute("""
            ALTER TABLE wellness_observations
            ADD COLUMN title TEXT NOT NULL DEFAULT ''
        """)

    db.execute("""
        CREATE TABLE IF NOT EXISTS reminder_series (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            pet_id INTEGER NOT NULL,
            title TEXT NOT NULL,
            description TEXT,
            category TEXT,
            recurrence TEXT NOT NULL DEFAULT 'none'
                CHECK (recurrence IN ('none', 'daily', 'weekly', 'monthly')),
            anchor_day INTEGER,
            is_active INTEGER NOT NULL DEFAULT 1,
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (pet_id) REFERENCES pets (id)
                ON DELETE CASCADE
        )
    """)

    db.execute("""
        CREATE TABLE IF NOT EXISTS reminder_occurrences (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            series_id INTEGER NOT NULL,
            title TEXT NOT NULL,
            description TEXT,
            category TEXT,
            due_date TEXT NOT NULL,
            due_time TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'scheduled'
                CHECK (status IN ('scheduled', 'completed')),
            completed_at TEXT,
            FOREIGN KEY (series_id) REFERENCES reminder_series (id)
                ON DELETE CASCADE
        )
    """)

    db.execute("""
        CREATE TABLE IF NOT EXISTS reminder_exceptions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            series_id INTEGER NOT NULL,
            due_date TEXT NOT NULL,
            UNIQUE (series_id, due_date),
            FOREIGN KEY (series_id) REFERENCES reminder_series (id)
                ON DELETE CASCADE
        )
    """)

    db.execute("""
        CREATE INDEX IF NOT EXISTS idx_reminder_series_pet
        ON reminder_series (pet_id, is_active)
    """)

    db.execute("""
        CREATE INDEX IF NOT EXISTS idx_reminder_occurrences_series_date
        ON reminder_occurrences (series_id, due_date, due_time)
    """)

    db.commit()
