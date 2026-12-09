import sqlite3
from flask import current_app, g

def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(
            current_app.config["DATABASE"]
        )
        g.db.row_factory = sqlite3.Row

    return g.db

def close_db(e=None):
    db = g.pop("db", None)

    if db is not None:
        db.close()

def init_db():
    db = get_db()

    db.execute("""
        CREATE TABLE IF NOT EXISTS pets (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            animal_type TEXT NOT NULL,
            breed TEXT,
            age REAL,
            weight REAL,
            weight_unit TEXT DEFAULT 'lbs'
        )
    """)

    db.execute("""
        CREATE TABLE IF NOT EXISTS care_activities (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            pet_id INTEGER NOT NULL,
            activity_type TEXT NOT NULL,
            activity_date TEXT NOT NULL,
            notes TEXT,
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
            FOREIGN KEY (pet_id) REFERENCES pets (id)
                ON DELETE CASCADE
        )
    """)

    db.commit()
