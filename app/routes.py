import os
import uuid

from flask import (
    Blueprint, render_template, request, redirect,
    url_for, flash, session, current_app
)
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
from app import db
from app.db import get_db
from functools import wraps

main = Blueprint("main", __name__)

ALLOWED_EXTENSIONS = {"jpg", "jpeg", "png", "gif", "webp"}

UNIVERSAL_TRACKING_CATEGORIES = [
    "Feeding & Nutrition",
    "Medication & Preventive Care",
    "Grooming & Hygiene",
    "Exercise & Activity",
    "Behavior & Enrichment",
    "Cleaning & Habitat Maintenance",
    "Environment & Water Conditions",
    "Weight & Measurements",
    "Veterinary Care",
    "Supplies & Product Tracking"
]


def save_tracking_categories(db, pet_id, selected_categories):
    db.execute(
        "DELETE FROM pet_tracking_categories WHERE pet_id = ?",
        (pet_id,)
    )

    seen_categories = set()

    for category in selected_categories:
        category = category.strip()

        if not category or len(category) > 50:
            continue

        category_key = category.casefold()

        if category_key in seen_categories:
            continue

        seen_categories.add(category_key)

        is_custom = int(
            category_key not in {
                item.casefold()
                for item in UNIVERSAL_TRACKING_CATEGORIES
            }
        )

        db.execute(
            """INSERT INTO pet_tracking_categories
            (pet_id, category_name, is_custom)
            VALUES (?, ?, ?)""",
            (pet_id, category, is_custom)
        )

def save_pet_photo(photo):
    if not photo or not photo.filename:
        return None

    filename = secure_filename(photo.filename)
    extension = filename.rsplit(".", 1)[-1].lower()

    if "." not in filename or extension not in ALLOWED_EXTENSIONS:
        raise ValueError("Please upload a JPG, PNG, GIF, or WEBP image.")

    new_filename = f"{uuid.uuid4().hex}.{extension}"

    photo.save(
        os.path.join(
            current_app.config["UPLOAD_FOLDER"],
            new_filename
        )
    )

    return new_filename

def delete_pet_photo(filename):
    if filename:
        photo_path = os.path.join(
            current_app.config["UPLOAD_FOLDER"],
            filename
        )

        if os.path.isfile(photo_path):
            os.remove(photo_path)

def login_required(view):
    @wraps(view)
    def wrapped_view(**kwargs):
        if "user_id" not in session:
            flash("Please log in to access your account.")
            return redirect(url_for("main.login"))

        return view(**kwargs)

    return wrapped_view

@main.route("/")
@login_required
def home():
    db = get_db()

    pets = db.execute(
        "SELECT * FROM pets WHERE user_id = ? ORDER BY name",
        (session["user_id"],)
    ).fetchall()

    pet_categories = {}

    for pet in pets:
        categories = db.execute(
            """SELECT category_name
            FROM pet_tracking_categories
            WHERE pet_id = ?
            ORDER BY category_name""",
            (pet["id"],)
        ).fetchall()

        pet_categories[pet["id"]] = [
            category["category_name"]
            for category in categories
        ]

    return render_template(
        "index.html",
        pets=pets,
        pet_categories=pet_categories,
        universal_categories=UNIVERSAL_TRACKING_CATEGORIES
    )

@main.route("/pets/add", methods=["POST"])
@login_required
def add_pet():
    db = get_db()
    name = request.form.get("name", "").strip()
    animal_type = request.form.get("animal_type", "").strip()
    sex = request.form.get("sex", "Unknown")
    breed = request.form.get("breed", "").strip()
    age = request.form.get("age") or None
    weight = request.form.get("weight") or None
    weight_unit = request.form.get("weight_unit", "lbs")
    photo = request.files.get("photo")
    photo_position = request.form.get("photo_position", "50% 50%")

    if not name or not animal_type:
        flash("Pet name and animal type are required.")
        return redirect(url_for("main.home"))

    selected_categories = [
        category.strip()
        for category in request.form.getlist("tracking_categories")
        if category.strip()
    ]

    if not selected_categories:
        flash("Please select at least one tracking category.")
        return redirect(url_for("main.home"))

    if any(len(category) > 50 for category in selected_categories):
        flash("Tracking category names cannot exceed 50 characters.")
        return redirect(url_for("main.home"))

    try:
        age = float(age) if age else None
        weight = float(weight) if weight else None

        if age is not None and age < 0:
            raise ValueError

        if weight is not None and weight <= 0:
            raise ValueError

    except ValueError:
        flash("Please enter a valid age and weight.")
        return redirect(url_for("main.home"))

    try:
        photo_filename = save_pet_photo(photo)
    except ValueError as error:
        flash(str(error))
        return redirect(url_for("main.home"))

    db.execute(
        """INSERT INTO pets
        (user_id, name, animal_type, sex, breed, age, weight, weight_unit,
        photo_filename, photo_position)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        (
            session["user_id"],
            name,
            animal_type,
            sex,
            breed,
            age,
            weight,
            weight_unit,
            photo_filename,
            photo_position
        )
    )
    pet_id = db.execute(
        "SELECT last_insert_rowid()"
    ).fetchone()[0]

    save_tracking_categories(
        db,
        pet_id,
        selected_categories
    )

    db.commit()
    flash(f"{name} was added successfully!")
    return redirect(url_for("main.home"))

@main.route("/pets/delete/<int:pet_id>", methods=["POST"])
@login_required
def delete_pet(pet_id):
    db = get_db()
    pet = db.execute(
        """SELECT id, photo_filename FROM pets
        WHERE id = ? AND user_id = ?""",
        (pet_id, session["user_id"])
    ).fetchone()

    if pet is None:
        flash("Pet profile not found.")
        return redirect(url_for("main.home"))

    db.execute(
        "DELETE FROM pets WHERE id = ? AND user_id = ?",
        (pet_id, session["user_id"])
    )
    db.commit()

    if pet["photo_filename"]:
        delete_pet_photo(pet["photo_filename"])

    flash("Pet profile deleted successfully!")
    return redirect(url_for("main.home"))


@main.route("/pets/edit/<int:pet_id>", methods=["GET", "POST"])
@login_required
def edit_pet(pet_id):
    db = get_db()
    pet = db.execute(
        "SELECT * FROM pets WHERE id = ? AND user_id = ?",
        (pet_id, session["user_id"])
    ).fetchone()

    if pet is None:
        flash("Pet profile not found.")
        return redirect(url_for("main.home"))

    if request.method == "POST":
        name = request.form.get("name", "").strip()
        animal_type = request.form.get("animal_type", "").strip()
        sex = request.form.get("sex", "Unknown")
        breed = request.form.get("breed", "").strip()
        age = request.form.get("age") or None
        weight = request.form.get("weight") or None
        weight_unit = request.form.get("weight_unit", "lbs")
        photo = request.files.get("photo")
        photo_position = request.form.get(
            "photo_position",
            pet["photo_position"] or "50% 50%"
        )

        if not name or not animal_type:
            flash("Pet name and animal type are required.")
            return redirect(url_for("main.edit_pet", pet_id=pet_id))

        selected_categories = [
            category.strip()
            for category in request.form.getlist("tracking_categories")
            if category.strip()
        ]

        if not selected_categories:
            flash("Please select at least one tracking category.")
            return redirect(url_for("main.edit_pet", pet_id=pet_id))

        if any(len(category) > 50 for category in selected_categories):
            flash("Tracking category names cannot exceed 50 characters.")
            return redirect(url_for("main.edit_pet", pet_id=pet_id))

        try:
            age = float(age) if age else None
            weight = float(weight) if weight else None

            if age is not None and age < 0:
                raise ValueError

            if weight is not None and weight <= 0:
                raise ValueError

        except ValueError:
            flash("Please enter a valid age and weight.")
            return redirect(url_for("main.edit_pet", pet_id=pet_id))

        try:
            new_photo_filename = save_pet_photo(photo)
        except ValueError as error:
            flash(str(error))
            return redirect(url_for("main.edit_pet", pet_id=pet_id))

        photo_filename = (
            new_photo_filename
            if new_photo_filename
            else pet["photo_filename"]
        )

        db.execute(
            """UPDATE pets
            SET name = ?, animal_type = ?, sex = ?, breed = ?,
                age = ?, weight = ?, weight_unit = ?,
                photo_filename = ?, photo_position = ?
            WHERE id = ? AND user_id = ?""",
            (
                name, animal_type, sex, breed, age, weight,
                weight_unit, photo_filename, photo_position,
                pet_id, session["user_id"]
            )
        )

        save_tracking_categories(
            db,
            pet_id,
            selected_categories
        )

        db.commit()

        if new_photo_filename and pet["photo_filename"]:
            delete_pet_photo(pet["photo_filename"])

        flash(f"{name}'s profile was updated successfully!")
        return redirect(url_for("main.home"))

    saved_categories = db.execute(
        """SELECT category_name, is_custom
        FROM pet_tracking_categories
        WHERE pet_id = ?
        ORDER BY category_name""",
        (pet_id,)
    ).fetchall()

    return render_template(
        "edit_pet.html",
        pet=pet,
        saved_categories=saved_categories,
        universal_categories=UNIVERSAL_TRACKING_CATEGORIES
    )



@main.route("/activities/add", methods=["GET", "POST"])
@login_required
def add_activity():
    db = get_db()

    pets = db.execute(
        "SELECT * FROM pets WHERE user_id = ? ORDER BY name",
        (session["user_id"],)
    ).fetchall()

    if not pets:
        flash("Please add a pet profile before recording an activity.")
        return redirect(url_for("main.home"))

    if request.method == "POST":
        pet_id = request.form.get("pet_id")
        title = request.form.get("title", "").strip()
        activity_type = request.form.get("activity_type", "").strip()
        activity_date = request.form.get("activity_date", "").strip()
        notes = request.form.get("notes", "").strip()
        is_important = 1 if request.form.get("is_important") == "1" else 0

        pet = db.execute(
            "SELECT id FROM pets WHERE id = ? AND user_id = ?",
            (pet_id, session["user_id"])
        ).fetchone()

        if not pet:
            flash("Please select a valid pet.")
            return redirect(url_for("main.add_activity"))

        categories = db.execute(
            """
            SELECT category_name
            FROM pet_tracking_categories
            WHERE pet_id = ?
            """,
            (pet_id,)
        ).fetchall()

        valid_categories = [
            category["category_name"] for category in categories
        ]

        if activity_type not in valid_categories:
            flash("Please select a valid tracking category for this pet.")
            return redirect(url_for("main.add_activity"))

        if not activity_date:
            flash("Please enter an activity date.")
            return redirect(url_for("main.add_activity"))

        db.execute(
            """INSERT INTO care_activities
            (pet_id, activity_type, activity_date, notes, is_important, title)
            VALUES (?, ?, ?, ?, ?, ?)""",
        (pet_id, activity_type, activity_date, notes, is_important, title)
        )
        
        db.commit()

        flash("Care activity recorded successfully!")
        return redirect(url_for("main.view_activities"))

    pet_categories = {}

    for pet in pets:
        categories = db.execute(
            """
            SELECT category_name
            FROM pet_tracking_categories
            WHERE pet_id = ?
            ORDER BY category_name
            """,
            (pet["id"],)
        ).fetchall()

        pet_categories[str(pet["id"])] = [
            category["category_name"] for category in categories
        ]

    return render_template(
        "add_activity.html",
        pets=pets,
        pet_categories=pet_categories
    )

@main.route("/activities")
@login_required
def view_activities():
    db = get_db()

    activities = db.execute("""
        SELECT care_activities.*, pets.name AS pet_name
        FROM care_activities
        JOIN pets ON care_activities.pet_id = pets.id
        WHERE pets.user_id = ?
        ORDER BY activity_date DESC, care_activities.id DESC
    """, (session["user_id"],)).fetchall()

    return render_template(
        "activities.html",
        activities=activities
    )


@main.route("/activities/edit/<int:activity_id>", methods=["GET", "POST"])
@login_required
def edit_activity(activity_id):
    db = get_db()

    activity = db.execute("""
        SELECT care_activities.*, pets.name AS pet_name
        FROM care_activities
        JOIN pets ON care_activities.pet_id = pets.id
        WHERE care_activities.id = ? AND pets.user_id = ?
    """, (activity_id, session["user_id"])).fetchone()

    if activity is None:
        flash("Care activity not found.")
        return redirect(url_for("main.view_activities"))

    categories = db.execute("""
        SELECT category_name
        FROM pet_tracking_categories
        WHERE pet_id = ?
        ORDER BY category_name
    """, (activity["pet_id"],)).fetchall()

    pet_categories = [
        category["category_name"] for category in categories
    ]

    # Preserve the existing category if it is no longer assigned to the pet.
    if activity["activity_type"] not in pet_categories:
        pet_categories.append(activity["activity_type"])

    if request.method == "POST":      
        title = request.form.get("title", "").strip()
        activity_type = request.form.get("activity_type", "").strip()
        activity_date = request.form.get("activity_date", "").strip()
        notes = request.form.get("notes", "").strip()
        is_important = (
            1 if request.form.get("is_important") == "1" else 0
        )

        if activity_type not in pet_categories:
            flash("Please select a valid tracking category for this pet.")
            return redirect(
                url_for("main.edit_activity", activity_id=activity_id)
            )

        if not activity_date:
            flash("Please enter an activity date.")
            return redirect(
                url_for("main.edit_activity", activity_id=activity_id)
            )

        db.execute("""
            UPDATE care_activities
            SET title = ?,
                activity_type = ?,
                activity_date = ?,
                notes = ?,
                is_important = ?
            WHERE id = ?
            AND pet_id IN (
                SELECT id FROM pets WHERE user_id = ?
            )
        """, (
            title,
            activity_type,
            activity_date,
            notes,
            is_important,
            activity_id,
            session["user_id"]
        ))

        db.commit()
        flash("Care activity updated successfully!")
        return redirect(url_for("main.view_activities"))

    return render_template(
        "edit_activity.html",
        activity=activity,
        pet_categories=pet_categories
    )


@main.route("/activities/delete/<int:activity_id>", methods=["POST"])
@login_required
def delete_activity(activity_id):
    db = get_db()

    activity = db.execute("""
        SELECT care_activities.id
        FROM care_activities
        JOIN pets ON care_activities.pet_id = pets.id
        WHERE care_activities.id = ? AND pets.user_id = ?
    """, (activity_id, session["user_id"])).fetchone()

    if activity is None:
        flash("Care activity not found.")
        return redirect(url_for("main.view_activities"))

    db.execute(
        "DELETE FROM care_activities WHERE id = ?",
        (activity_id,)
    )
    db.commit()

    flash("Care activity deleted successfully!")
    return redirect(url_for("main.view_activities"))


@main.route("/observations/add", methods=["GET", "POST"])
@login_required
def add_observation():
    db = get_db()

    pets = db.execute(
        "SELECT * FROM pets WHERE user_id = ? ORDER BY name",
        (session["user_id"],)
    ).fetchall()

    if request.method == "POST":
        pet_id = request.form.get("pet_id")
        observation_date = request.form.get("observation_date", "").strip()
        category = request.form.get("category", "").strip()
        title = request.form.get("title", "").strip()
        description = request.form.get("description", "").strip()
        is_important = 1 if request.form.get("is_important") == "1" else 0

        pet = db.execute(
            "SELECT id FROM pets WHERE id = ? AND user_id = ?",
            (pet_id, session["user_id"])
        ).fetchone()

        if pet is None:
            flash("Please select one of your pets.")
            return redirect(url_for("main.add_observation"))

        categories = db.execute(
            """
            SELECT category_name
            FROM pet_tracking_categories
            WHERE pet_id = ?
            """,
            (pet_id,)
        ).fetchall()

        valid_categories = [
            item["category_name"] for item in categories
        ]

        if category not in valid_categories:
            flash("Please select a valid tracking category for this pet.")
            return redirect(url_for("main.add_observation"))

        if not observation_date or not description:
            flash("Please complete all required fields.")
            return redirect(url_for("main.add_observation"))

        db.execute("""
            INSERT INTO wellness_observations
            (pet_id, observation_date, category, title, description, is_important)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (
            pet_id,
            observation_date,
            category,
            title,
            description,
            is_important
        ))

        db.commit()

        flash("Wellness observation added successfully!")
        return redirect(url_for("main.view_observations"))

    pet_categories = {}

    for pet in pets:
        categories = db.execute(
            """
            SELECT category_name
            FROM pet_tracking_categories
            WHERE pet_id = ?
            ORDER BY category_name
            """,
            (pet["id"],)
        ).fetchall()

        pet_categories[str(pet["id"])] = [
            category["category_name"] for category in categories
        ]

    return render_template(
        "add_observation.html",
        pets=pets,
        pet_categories=pet_categories
    )


@main.route("/observations")
@login_required
def view_observations():
    db = get_db()

    observations = db.execute("""
        SELECT wellness_observations.*, pets.name AS pet_name
        FROM wellness_observations
        JOIN pets ON wellness_observations.pet_id = pets.id
        WHERE pets.user_id = ?
        ORDER BY observation_date DESC, wellness_observations.id DESC
    """, (session["user_id"],)).fetchall()

    return render_template(
        "observations.html",
        observations=observations
    )


@main.route("/observations/edit/<int:observation_id>", methods=["GET", "POST"])
@login_required
def edit_observation(observation_id):
    db = get_db()

    observation = db.execute("""
        SELECT wellness_observations.*, pets.name AS pet_name
        FROM wellness_observations
        JOIN pets ON wellness_observations.pet_id = pets.id
        WHERE wellness_observations.id = ? AND pets.user_id = ?
    """, (observation_id, session["user_id"])).fetchone()

    if observation is None:
        flash("Wellness observation not found.")
        return redirect(url_for("main.view_observations"))

    categories = db.execute("""
        SELECT category_name
        FROM pet_tracking_categories
        WHERE pet_id = ?
        ORDER BY category_name
    """, (observation["pet_id"],)).fetchall()

    pet_categories = [
        category["category_name"] for category in categories
    ]

    # Preserve the existing category if it is no longer assigned to the pet.
    if observation["category"] not in pet_categories:
        pet_categories.append(observation["category"])

    if request.method == "POST":
        observation_date = request.form.get("observation_date", "").strip()
        category = request.form.get("category", "").strip()
        title = request.form.get("title", "").strip()
        description = request.form.get("description", "").strip()
        is_important = (
            1 if request.form.get("is_important") == "1" else 0
        )

        if category not in pet_categories:
            flash("Please select a valid tracking category for this pet.")
            return redirect(
                url_for(
                    "main.edit_observation",
                    observation_id=observation_id
                )
            )

        if not observation_date or not description:
            flash("Please complete all required fields.")
            return redirect(
                url_for(
                    "main.edit_observation",
                    observation_id=observation_id
                )
            )

        db.execute("""
            UPDATE wellness_observations
            SET observation_date = ?,
                category = ?,
                title = ?,
                description = ?,
                is_important = ?
            WHERE id = ?
            AND pet_id IN (
                SELECT id FROM pets WHERE user_id = ?
            )
        """, (
            observation_date,
            category,
            title,
            description,
            is_important,
            observation_id,
            session["user_id"]
        ))

        db.commit()
        flash("Wellness observation updated successfully!")
        return redirect(url_for("main.view_observations"))

    return render_template(
        "edit_observation.html",
        observation=observation,
        pet_categories=pet_categories
    )


@main.route("/observations/delete/<int:observation_id>", methods=["POST"])
@login_required
def delete_observation(observation_id):
    db = get_db()

    observation = db.execute("""
        SELECT wellness_observations.id
        FROM wellness_observations
        JOIN pets ON wellness_observations.pet_id = pets.id
        WHERE wellness_observations.id = ? AND pets.user_id = ?
    """, (observation_id, session["user_id"])).fetchone()

    if observation is None:
        flash("Wellness observation not found.")
        return redirect(url_for("main.view_observations"))

    db.execute(
        "DELETE FROM wellness_observations WHERE id = ?",
        (observation_id,)
    )
    db.commit()

    flash("Wellness observation deleted successfully!")
    return redirect(url_for("main.view_observations"))


@main.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        confirm_password = request.form.get("confirm_password", "")
        recovery_question = request.form.get("recovery_question", "")
        recovery_answer = request.form.get("recovery_answer", "").strip()

        if not all([
            username,
            password,
            confirm_password,
            recovery_question,
            recovery_answer
        ]):
            flash("Please complete all fields.")
            return redirect(url_for("main.register"))

        allowed_questions = [
            "What was the name of your first pet?",
            "What city were you born in?",
            "What was your childhood nickname?",
            "What was the name of your favorite childhood teacher?"
        ]

        if recovery_question not in allowed_questions:
            flash("Please select a valid security question.")
            return redirect(url_for("main.register"))

        if len(username) < 3:
            flash("Username must be at least 3 characters long.")
            return redirect(url_for("main.register"))

        if len(password) < 8:
            flash("Password must be at least 8 characters long.")
            return redirect(url_for("main.register"))

        if password != confirm_password:
            flash("Passwords do not match.")
            return redirect(url_for("main.register"))

        db = get_db()

        existing_user = db.execute(
            "SELECT id FROM users WHERE username = ?",
            (username,)
        ).fetchone()

        if existing_user:
            flash("That username is already taken.")
            return redirect(url_for("main.register"))

        password_hash = generate_password_hash(password)
        recovery_answer_hash = generate_password_hash(
            recovery_answer.casefold()
        )

        user_count = db.execute(
            "SELECT COUNT(*) AS total FROM users"
        ).fetchone()["total"]

        cursor = db.execute("""
            INSERT INTO users (
                username,
                password_hash,
                recovery_question,
                recovery_answer_hash
            )
            VALUES (?, ?, ?, ?)
        """, (
            username,
            password_hash,
            recovery_question,
            recovery_answer_hash
        ))

        user_id = cursor.lastrowid

        if user_count == 0:
            db.execute(
                "UPDATE pets SET user_id = ? WHERE user_id IS NULL",
                (user_id,)
            )

        db.commit()

        session.clear()
        session["user_id"] = user_id
        session["username"] = username

        flash("Your account was created successfully!")
        return redirect(url_for("main.home"))

    return render_template("register.html")


@main.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")

        if not username or not password:
            flash("Please enter your username and password.")
            return redirect(url_for("main.login"))

        db = get_db()

        user = db.execute(
            "SELECT * FROM users WHERE username = ?",
            (username,)
        ).fetchone()

        if user is None or not check_password_hash(
            user["password_hash"], password
        ):
            flash("Invalid username or password.")
            return redirect(url_for("main.login"))

        session.clear()
        session["user_id"] = user["id"]
        session["username"] = user["username"]

        flash("You have successfully logged in!")
        return redirect(url_for("main.home"))

    return render_template("login.html")


@main.route("/logout", methods=["POST"])
def logout():
    session.clear()
    flash("You have successfully logged out.")
    return redirect(url_for("main.login"))

@main.route("/account/recovery", methods=["GET", "POST"])
@login_required
def update_recovery():
    db = get_db()

    allowed_questions = [
        "What was the name of your first pet?",
        "What city were you born in?",
        "What was your childhood nickname?",
        "What was the name of your favorite childhood teacher?"
    ]

    if request.method == "POST":
        recovery_question = request.form.get("recovery_question", "")
        recovery_answer = request.form.get("recovery_answer", "").strip()

        if recovery_question not in allowed_questions or not recovery_answer:
            flash("Please select a question and provide an answer.")
            return redirect(url_for("main.update_recovery"))

        recovery_answer_hash = generate_password_hash(
            recovery_answer.casefold()
        )

        db.execute("""
            UPDATE users
            SET recovery_question = ?, recovery_answer_hash = ?
            WHERE id = ?
        """, (
            recovery_question,
            recovery_answer_hash,
            session["user_id"]
        ))

        db.commit()

        flash("Your recovery information was saved successfully!")
        return redirect(url_for("main.home"))

    return render_template("recovery_setup.html")

@main.route("/forgot-password", methods=["GET", "POST"])
def forgot_password():
    if request.method == "POST":
        username = request.form.get("username", "").strip()

        db = get_db()

        user = db.execute(
            """
            SELECT username, recovery_question
            FROM users
            WHERE username = ?
            """,
            (username,)
        ).fetchone()

        if not user or not user["recovery_question"]:
            flash("No recovery information is available for that username.")
            return redirect(url_for("main.forgot_password"))

        return render_template(
            "reset_password.html",
            username=user["username"],
            recovery_question=user["recovery_question"]
        )

    return render_template("forgot_password.html")

@main.route("/reset-password", methods=["POST"])
def reset_password():
    username = request.form.get("username", "").strip()
    recovery_answer = request.form.get("recovery_answer", "").strip()
    new_password = request.form.get("new_password", "")
    confirm_password = request.form.get("confirm_password", "")

    db = get_db()

    user = db.execute(
        """
        SELECT id, recovery_answer_hash
        FROM users
        WHERE username = ?
        """,
        (username,)
    ).fetchone()

    if not user or not user["recovery_answer_hash"]:
        flash("Unable to verify your recovery information.")
        return redirect(url_for("main.forgot_password"))

    if not check_password_hash(
        user["recovery_answer_hash"],
        recovery_answer.casefold()
    ):
        flash("The security answer is incorrect.")
        return redirect(url_for("main.forgot_password"))

    if len(new_password) < 8:
        flash("Your new password must be at least 8 characters long.")
        return redirect(url_for("main.forgot_password"))

    if new_password != confirm_password:
        flash("Your passwords do not match.")
        return redirect(url_for("main.forgot_password"))

    new_password_hash = generate_password_hash(new_password)

    db.execute(
        "UPDATE users SET password_hash = ? WHERE id = ?",
        (new_password_hash, user["id"])
    )

    db.commit()

    flash("Your password was reset successfully. You can now log in.")
    return redirect(url_for("main.login"))

@main.route("/calendar")
@login_required
def calendar():
    db = get_db()

    pets = db.execute(
        """
        SELECT id, name
        FROM pets
        WHERE user_id = ?
        ORDER BY name
        """,
        (session["user_id"],)
    ).fetchall()

    pets = [dict(pet) for pet in pets]

    activities = db.execute(
        """
        SELECT
            care_activities.id,
            care_activities.pet_id,
            care_activities.title,
            care_activities.activity_type AS event_type,
            care_activities.activity_date AS event_date,
            care_activities.notes AS description,
            care_activities.is_important,
            pets.name AS pet_name,
            'activity' AS event_category
        FROM care_activities
        JOIN pets ON care_activities.pet_id = pets.id
        WHERE pets.user_id = ?
        """,
        (session["user_id"],)
    ).fetchall()

    observations = db.execute(
        """
        SELECT
            wellness_observations.id,
            wellness_observations.pet_id,
            wellness_observations.title,
            wellness_observations.category AS event_type,
            wellness_observations.observation_date AS event_date,
            wellness_observations.description,
            wellness_observations.is_important,
            pets.name AS pet_name,
            'observation' AS event_category
        FROM wellness_observations
        JOIN pets ON wellness_observations.pet_id = pets.id
        WHERE pets.user_id = ?
        """,
        (session["user_id"],)
    ).fetchall()

    events = [dict(event) for event in activities]
    events.extend(dict(event) for event in observations)

    return render_template(
        "calendar.html",
        pets=pets,
        events=events
    )