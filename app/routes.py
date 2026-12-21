import os
import uuid
from calendar import monthrange
from datetime import datetime, date, timedelta
import math
import json
from app.subcategories import DEFAULT_SUBCATEGORIES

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
        """
        SELECT
            pets.*,
            COALESCE(
                (
                    SELECT om.numeric_value
                    FROM wellness_observations wo
                    JOIN observation_measurements om
                        ON wo.id = om.observation_id
                    WHERE wo.pet_id = pets.id
                        AND om.measurement_name = 'Weight'
                        AND om.measurement_type = 'numeric'
                    ORDER BY wo.observation_date DESC, wo.id DESC
                    LIMIT 1
                ),
                pets.weight
            ) AS current_weight,
            COALESCE(
                (
                    SELECT om.unit
                    FROM wellness_observations wo
                    JOIN observation_measurements om
                        ON wo.id = om.observation_id
                    WHERE wo.pet_id = pets.id
                        AND om.measurement_name = 'Weight'
                        AND om.measurement_type = 'numeric'
                    ORDER BY wo.observation_date DESC, wo.id DESC
                    LIMIT 1
                ),
                pets.weight_unit
            ) AS current_weight_unit
        FROM pets
        WHERE pets.user_id = ?
        ORDER BY pets.name
        """,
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
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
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

    if weight is not None:
        if "Weight & Measurements" not in selected_categories:
            selected_categories.append("Weight & Measurements")

    save_tracking_categories(
        db,
        pet_id,
        selected_categories
    )

    if weight is not None:
        weight_definition = db.execute(
            """
            SELECT
                d.id,
                v.id AS version_id
            FROM measurement_definitions d
            JOIN measurement_definition_versions v
                ON d.id = v.definition_id
            WHERE d.user_id = ?
                AND LOWER(TRIM(d.name)) = 'weight'
                AND d.is_active = 1
                AND v.is_current = 1
                AND v.measurement_type = 'numeric'
            ORDER BY d.id DESC
            LIMIT 1
            """,
            (session["user_id"],)
        ).fetchone()

        if weight_definition is None:
            cursor = db.execute(
                """
                INSERT INTO measurement_definitions
                (user_id, name, availability)
                VALUES (?, 'Weight', 'both')
                """,
                (session["user_id"],)
            )

            definition_id = cursor.lastrowid

            cursor = db.execute(
                """
                INSERT INTO measurement_definition_versions
                (definition_id, version_number, measurement_type, unit)
                VALUES (?, 1, 'numeric', NULL)
                """,
                (definition_id,)
            )

            version_id = cursor.lastrowid
        else:
            version_id = weight_definition["version_id"]

        cursor = db.execute(
            """
            INSERT INTO wellness_observations
            (pet_id, observation_date, category, title, description, is_important)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                pet_id,
                date.today().isoformat(),
                "Weight & Measurements",
                "Initial Weight",
                "Initial weight recorded when the pet profile was created.",
                0
            )
        )

        observation_id = cursor.lastrowid

        db.execute(
            """
            INSERT INTO observation_measurements (
                observation_id,
                definition_version_id,
                measurement_name,
                measurement_type,
                numeric_value,
                unit
            )
            VALUES (?, ?, 'Weight', 'numeric', ?, ?)
            """,
            (
                observation_id,
                version_id,
                weight,
                weight_unit
            )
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

            if age is not None and age < 0:
                raise ValueError

        except ValueError:
            flash("Please enter a valid age.")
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
                age = ?, photo_filename = ?, photo_position = ?
            WHERE id = ? AND user_id = ?""",
            (
                name, animal_type, sex, breed, age,
                photo_filename, photo_position,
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

    category_aliases = {
        "Cleaning & Hygiene": "Cleaning & Habitat Maintenance",
        "Supply Tracking": "Supplies & Product Tracking",
        "Medication & Preventive Care": "Medication & Preventative Care",
    }

    def normalize_category(category):
        return category_aliases.get(category, category)

    if request.method == "POST":
        pet_id = request.form.get("pet_id")
        title = request.form.get("title", "").strip()
        activity_type = request.form.get("activity_type", "").strip()
        subcategory = request.form.get("subcategory", "").strip()
        new_subcategory = request.form.get("new_subcategory", "").strip()
        activity_date = request.form.get("activity_date", "").strip()
        notes = request.form.get("notes", "").strip()
        is_important = (
            1 if request.form.get("is_important") == "1" else 0
        )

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

        normalized_activity_type = normalize_category(activity_type)

        default_options = DEFAULT_SUBCATEGORIES.get(
            normalized_activity_type, {}
        ).get("activity", [])

        if new_subcategory:
            if len(new_subcategory) > 100:
                flash("Subcategory names must be 100 characters or fewer.")
                return redirect(url_for("main.add_activity"))

            if any(
                option.casefold() == new_subcategory.casefold()
                for option in default_options
            ):
                flash("That subcategory is already available by default.")
                return redirect(url_for("main.add_activity"))

            existing_custom = db.execute(
                """
                SELECT id
                FROM user_subcategories
                WHERE user_id = ?
                    AND category_name = ?
                    AND record_type = 'activity'
                    AND LOWER(subcategory_name) = LOWER(?)
                """,
                (
                    session["user_id"],
                    activity_type,
                    new_subcategory
                )
            ).fetchone()

            if existing_custom:
                flash("That custom subcategory already exists.")
                return redirect(url_for("main.add_activity"))

            db.execute(
                """
                INSERT INTO user_subcategories (
                    user_id,
                    category_name,
                    record_type,
                    subcategory_name
                )
                VALUES (?, ?, 'activity', ?)
                """,
                (
                    session["user_id"],
                    activity_type,
                    new_subcategory
                )
            )

            subcategory = new_subcategory

        elif subcategory:
            custom_options = db.execute(
                """
                SELECT subcategory_name
                FROM user_subcategories
                WHERE user_id = ?
                    AND category_name = ?
                    AND record_type = 'activity'
                """,
                (session["user_id"], activity_type)
            ).fetchall()

            valid_subcategories = default_options + [
                option["subcategory_name"]
                for option in custom_options
            ]

            if subcategory not in valid_subcategories:
                flash("Please select a valid activity subcategory.")
                return redirect(url_for("main.add_activity"))

        else:
            subcategory = None

        if not activity_date:
            flash("Please enter an activity date.")
            return redirect(url_for("main.add_activity"))

        version_ids = request.form.getlist("measurement_version_id[]")
        measurement_values = request.form.getlist("measurement_value[]")
        measurement_labels = request.form.getlist("measurement_label[]")

        if not (
            len(version_ids) == len(measurement_values)
            == len(measurement_labels)
        ):
            flash("Please check your measurement entries and try again.")
            return redirect(url_for("main.add_activity"))

        validated_measurements = []

        for version_id, value, label in zip(
            version_ids, measurement_values, measurement_labels
        ):
            label = label.strip()

            if len(label) > 100:
                flash("Measurement labels must be 100 characters or fewer.")
                return redirect(url_for("main.add_activity"))

            try:
                version_id = int(version_id)
            except (TypeError, ValueError):
                flash("Please select a valid measurement.")
                return redirect(url_for("main.add_activity"))

            definition = db.execute(
                """
                SELECT
                    d.id AS definition_id,
                    d.name,
                    d.availability,
                    v.id AS version_id,
                    v.measurement_type,
                    v.unit,
                    v.rating_labels
                FROM measurement_definitions d
                JOIN measurement_definition_versions v
                    ON d.id = v.definition_id
                WHERE v.id = ?
                    AND d.user_id = ?
                    AND d.is_active = 1
                    AND v.is_current = 1
                """,
                (version_id, session["user_id"])
            ).fetchone()

            if not definition:
                flash("One of your selected measurements is no longer available.")
                return redirect(url_for("main.add_activity"))

            applicability = db.execute(
                """
                SELECT category_name
                FROM measurement_applicability
                WHERE definition_id = ?
                    AND record_type = 'activity'
                """,
                (definition["definition_id"],)
            ).fetchall()

            if applicability:
                allowed_categories = {
                    normalize_category(row["category_name"])
                    for row in applicability
                }

                if normalized_activity_type not in allowed_categories:
                    flash(
                        "One of your selected measurements does not apply "
                        "to this activity category."
                    )
                    return redirect(url_for("main.add_activity"))

            elif definition["availability"] not in ("activity", "both"):
                flash("One of your selected measurements is not available for care activities.")
                return redirect(url_for("main.add_activity"))

            numeric_value = None
            rating_value = None

            if definition["measurement_type"] == "numeric":
                try:
                    numeric_value = float(value)
                except (TypeError, ValueError):
                    flash("Please enter a valid numerical measurement.")
                    return redirect(url_for("main.add_activity"))

                if not math.isfinite(numeric_value):
                    flash("Please enter a finite numerical measurement.")
                    return redirect(url_for("main.add_activity"))

            elif definition["measurement_type"] == "rating":
                try:
                    rating_value = int(value)
                except (TypeError, ValueError):
                    flash("Please select a valid rating.")
                    return redirect(url_for("main.add_activity"))

                if rating_value not in range(1, 6):
                    flash("Ratings must be between 1 and 5.")
                    return redirect(url_for("main.add_activity"))

            else:
                flash("Invalid measurement type.")
                return redirect(url_for("main.add_activity"))

            validated_measurements.append({
                "version_id": definition["version_id"],
                "name": definition["name"],
                "type": definition["measurement_type"],
                "unit": definition["unit"],
                "rating_labels": definition["rating_labels"],
                "numeric_value": numeric_value,
                "rating_value": rating_value,
                "label": label or None
            })

        cursor = db.execute(
            """
            INSERT INTO care_activities
            (
                pet_id,
                activity_type,
                subcategory,
                activity_date,
                notes,
                is_important,
                title
            )
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                pet_id,
                activity_type,
                subcategory,
                activity_date,
                notes,
                is_important,
                title
            )
        )

        activity_id = cursor.lastrowid

        if title:
            db.execute(
                """
                INSERT OR IGNORE INTO saved_titles
                (user_id, title, record_type, category)
                VALUES (?, ?, 'activity', ?)
                """,
                (session["user_id"], title, activity_type)
            )

        for measurement in validated_measurements:
            db.execute(
                """
                INSERT INTO activity_measurements (
                    activity_id,
                    definition_version_id,
                    measurement_name,
                    measurement_type,
                    numeric_value,
                    unit,
                    rating_value,
                    rating_labels,
                    measurement_label
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    activity_id,
                    measurement["version_id"],
                    measurement["name"],
                    measurement["type"],
                    measurement["numeric_value"],
                    measurement["unit"],
                    measurement["rating_value"],
                    measurement["rating_labels"],
                    measurement["label"]
                )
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

    custom_subcategories = db.execute(
        """
        SELECT category_name, subcategory_name
        FROM user_subcategories
        WHERE user_id = ? AND record_type = 'activity'
        ORDER BY subcategory_name
        """,
        (session["user_id"],)
    ).fetchall()

    custom_by_category = {}

    for option in custom_subcategories:
        custom_by_category.setdefault(
            option["category_name"], []
        ).append(option["subcategory_name"])

    categories_with_predefined_subcategories = []

    for categories in pet_categories.values():
        for category in categories:
            default_category = normalize_category(category)

            default_options = DEFAULT_SUBCATEGORIES.get(
                default_category, {}
            ).get("activity", [])

            if default_options:
                categories_with_predefined_subcategories.append(category)

    subcategory_options = {}

    for categories in pet_categories.values():
        for category in categories:
            if category in subcategory_options:
                continue

            default_category = normalize_category(category)

            default_options = DEFAULT_SUBCATEGORIES.get(
                default_category, {}
            ).get("activity", [])

            custom_options = custom_by_category.get(category, [])

            subcategory_options[category] = (
                default_options + custom_options
            )

    saved_titles = db.execute(
        """
        SELECT title, category
        FROM saved_titles
        WHERE user_id = ? AND record_type = 'activity'
        ORDER BY title
        """,
        (session["user_id"],)
    ).fetchall()

    titles_by_category = {}

    for saved_title in saved_titles:
        category = saved_title["category"]
        titles_by_category.setdefault(category, []).append(
            saved_title["title"]
        )

    measurement_definitions = []

    for definition in db.execute(
        """
        SELECT
            d.id,
            d.name,
            d.availability,
            v.id AS version_id,
            v.measurement_type,
            v.unit,
            v.rating_labels
        FROM measurement_definitions d
        JOIN measurement_definition_versions v
            ON d.id = v.definition_id
        WHERE d.user_id = ?
            AND d.is_active = 1
            AND v.is_current = 1
        ORDER BY d.name
        """,
        (session["user_id"],)
    ).fetchall():

        definition_data = dict(definition)

        applicability = db.execute(
            """
            SELECT category_name
            FROM measurement_applicability
            WHERE definition_id = ?
                AND record_type = 'activity'
            ORDER BY category_name
            """,
            (definition["id"],)
        ).fetchall()

        all_applicability = db.execute(
            """
            SELECT id
            FROM measurement_applicability
            WHERE definition_id = ?
            """,
            (definition["id"],)
        ).fetchall()

        definition_data["categories"] = [
            normalize_category(row["category_name"])
            for row in applicability
        ]

        definition_data["legacy"] = len(all_applicability) == 0

        measurement_definitions.append(definition_data)

    return render_template(
        "add_activity.html",
        pets=pets,
        pet_categories=pet_categories,
        subcategory_options=subcategory_options,
        categories_with_predefined_subcategories=categories_with_predefined_subcategories,
        saved_titles=titles_by_category,
        measurement_definitions=measurement_definitions
    )


@main.route("/measurements/add", methods=["GET", "POST"])
@login_required
def add_measurement_definition():
    db = get_db()

    return_to = request.args.get(
        "return_to",
        request.form.get("return_to", "activity")
    )

    if return_to not in ("activity", "observation"):
        return_to = "activity"

    category_aliases = {
        "Medication & Preventive Care": "Medication & Preventative Care"
    }

    def normalize_category(category):
        category = category.strip()
        return category_aliases.get(category, category)

    available_categories = list(DEFAULT_SUBCATEGORIES.keys())

    custom_categories = db.execute(
        """
        SELECT DISTINCT ptc.category_name
        FROM pet_tracking_categories ptc
        JOIN pets p ON p.id = ptc.pet_id
        WHERE p.user_id = ?
        ORDER BY ptc.category_name
        """,
        (session["user_id"],)
    ).fetchall()

    for row in custom_categories:
        category = normalize_category(row["category_name"])

        if category and category not in available_categories:
            available_categories.append(category)

    selected_record_types = []
    selected_activity_categories = []
    selected_observation_categories = []

    if request.method == "POST":
        name = request.form.get("name", "").strip()
        measurement_type = request.form.get(
            "measurement_type", ""
        ).strip()
        unit = request.form.get("unit", "").strip()

        selected_record_types = request.form.getlist("record_types")

        selected_activity_categories = [
            normalize_category(category)
            for category in request.form.getlist("activity_categories")
        ]

        selected_observation_categories = [
            normalize_category(category)
            for category in request.form.getlist("observation_categories")
        ]

        valid_record_types = {"activity", "observation"}

        if (
            not selected_record_types
            or any(
                record_type not in valid_record_types
                for record_type in selected_record_types
            )
        ):
            flash("Please select at least one record type.")

        elif not name or len(name) > 100:
            flash(
                "Please enter a measurement name "
                "(100 characters or fewer)."
            )

        elif measurement_type not in ("numeric", "rating"):
            flash("Please select a valid measurement type.")

        elif (
            "activity" in selected_record_types
            and not selected_activity_categories
        ):
            flash(
                "Please select at least one Care Activity category."
            )

        elif (
            "observation" in selected_record_types
            and not selected_observation_categories
        ):
            flash(
                "Please select at least one Wellness Observation category."
            )

        elif any(
            category not in available_categories
            for category in (
                selected_activity_categories
                + selected_observation_categories
            )
        ):
            flash("Please select valid tracking categories.")

        else:
            existing = db.execute(
                """
                SELECT id
                FROM measurement_definitions
                WHERE user_id = ? AND LOWER(name) = LOWER(?)
                """,
                (session["user_id"], name)
            ).fetchone()

            if existing:
                flash("You already have a measurement with that name.")

            else:
                if measurement_type == "rating":
                    unit = None
                    rating_labels = json.dumps([
                        "Very low",
                        "Low",
                        "Moderate",
                        "High",
                        "Very high"
                    ])
                else:
                    rating_labels = None
                    unit = unit or None

                availability = (
                    "both"
                    if len(selected_record_types) == 2
                    else selected_record_types[0]
                )

                cursor = db.execute(
                    """
                    INSERT INTO measurement_definitions
                    (user_id, name, availability)
                    VALUES (?, ?, ?)
                    """,
                    (session["user_id"], name, availability)
                )

                definition_id = cursor.lastrowid

                version_cursor = db.execute(
                    """
                    INSERT INTO measurement_definition_versions
                    (definition_id, version_number, measurement_type,
                     unit, rating_labels, is_current)
                    VALUES (?, 1, ?, ?, ?, 1)
                    """,
                    (
                        definition_id,
                        measurement_type,
                        unit,
                        rating_labels
                    )
                )

                # Save the selected category applicability.
                applicability_entries = []

                if "activity" in selected_record_types:
                    applicability_entries.extend(
                        [
                            (definition_id, "activity", category)
                            for category in selected_activity_categories
                        ]
                    )

                if "observation" in selected_record_types:
                    applicability_entries.extend(
                        [
                            (definition_id, "observation", category)
                            for category in selected_observation_categories
                        ]
                    )

                db.executemany(
                    """
                    INSERT INTO measurement_applicability
                    (definition_id, record_type, category_name)
                    VALUES (?, ?, ?)
                    """,
                    applicability_entries
                )

                db.commit()

                if return_to == "observation":
                    return redirect(url_for(
                        "main.add_observation",
                        measurement_id=version_cursor.lastrowid
                    ))

                return redirect(url_for(
                    "main.add_activity",
                    measurement_id=version_cursor.lastrowid
                ))

    return render_template(
        "add_measurement_definition.html",
        return_to=return_to,
        available_categories=available_categories,
        selected_record_types=selected_record_types,
        selected_activity_categories=selected_activity_categories,
        selected_observation_categories=selected_observation_categories
    )


@main.route("/measurements", methods=["GET"])
@login_required
def manage_measurements():
    db = get_db()

    return_to = request.args.get("return_to", "activity")

    if return_to not in ("activity", "observation"):
        return_to = "activity"

    measurements = db.execute(
        """
        SELECT
            d.id,
            d.name,
            d.availability,
            d.is_active,
            v.measurement_type,
            v.unit,
            CASE
                WHEN EXISTS (
                    SELECT 1
                    FROM measurement_definition_versions versions
                    JOIN activity_measurements am
                        ON am.definition_version_id = versions.id
                    WHERE versions.definition_id = d.id
                )
                OR EXISTS (
                    SELECT 1
                    FROM measurement_definition_versions versions
                    JOIN observation_measurements om
                        ON om.definition_version_id = versions.id
                    WHERE versions.definition_id = d.id
                )
                THEN 1
                ELSE 0
            END AS has_records
        FROM measurement_definitions d
        LEFT JOIN measurement_definition_versions v
            ON v.definition_id = d.id
            AND v.is_current = 1
        WHERE d.user_id = ?
        ORDER BY d.name COLLATE NOCASE
        """,
        (session["user_id"],)
    ).fetchall()

    return render_template(
        "manage_measurements.html",
        measurements=measurements,
        return_to=return_to
    )


@main.route(
    "/measurements/<int:definition_id>/delete",
    methods=["POST"]
)
@login_required
def delete_measurement_definition(definition_id):
    db = get_db()

    return_to = request.form.get("return_to", "activity")

    if return_to not in ("activity", "observation"):
        return_to = "activity"

    definition = db.execute(
        """
        SELECT id
        FROM measurement_definitions
        WHERE id = ? AND user_id = ?
        """,
        (definition_id, session["user_id"])
    ).fetchone()

    if not definition:
        flash("Measurement not found.")
        return redirect(
            url_for("main.manage_measurements", return_to=return_to)
        )

    has_records = db.execute(
        """
        SELECT
            EXISTS (
                SELECT 1
                FROM measurement_definition_versions v
                JOIN activity_measurements am
                    ON am.definition_version_id = v.id
                WHERE v.definition_id = ?
            )
            OR
            EXISTS (
                SELECT 1
                FROM measurement_definition_versions v
                JOIN observation_measurements om
                    ON om.definition_version_id = v.id
                WHERE v.definition_id = ?
            )
        """,
        (definition_id, definition_id)
    ).fetchone()[0]

    if has_records:
        flash(
            "This measurement has historical records and cannot be "
            "permanently deleted. Deactivate it instead."
        )
    else:
        db.execute(
            """
            DELETE FROM measurement_definitions
            WHERE id = ? AND user_id = ?
            """,
            (definition_id, session["user_id"])
        )
        db.commit()
        flash("Measurement deleted successfully.")

    return redirect(
        url_for("main.manage_measurements", return_to=return_to)
    )


@main.route(
    "/measurements/<int:definition_id>/toggle-status",
    methods=["POST"]
)
@login_required
def toggle_measurement_status(definition_id):
    db = get_db()

    return_to = request.form.get("return_to", "activity")

    if return_to not in ("activity", "observation"):
        return_to = "activity"

    definition = db.execute(
        """
        SELECT id, is_active
        FROM measurement_definitions
        WHERE id = ? AND user_id = ?
        """,
        (definition_id, session["user_id"])
    ).fetchone()

    if not definition:
        flash("Measurement not found.")
    else:
        new_status = 0 if definition["is_active"] else 1

        db.execute(
            """
            UPDATE measurement_definitions
            SET is_active = ?,
                updated_at = CURRENT_TIMESTAMP
            WHERE id = ? AND user_id = ?
            """,
            (new_status, definition_id, session["user_id"])
        )
        db.commit()

        flash(
            "Measurement deactivated."
            if new_status == 0
            else "Measurement reactivated."
        )

    return redirect(
        url_for("main.manage_measurements", return_to=return_to)
    )


@main.route(
    "/measurements/<int:definition_id>/edit",
    methods=["GET", "POST"]
)
@login_required
def edit_measurement_definition(definition_id):
    db = get_db()

    return_to = request.args.get(
        "return_to",
        request.form.get("return_to", "activity")
    )

    if return_to not in ("activity", "observation"):
        return_to = "activity"

    definition = db.execute(
        """
        SELECT *
        FROM measurement_definitions
        WHERE id = ? AND user_id = ?
        """,
        (definition_id, session["user_id"])
    ).fetchone()

    if not definition:
        flash("Measurement not found.")
        return redirect(
            url_for("main.manage_measurements", return_to=return_to)
        )

    current_version = db.execute(
        """
        SELECT *
        FROM measurement_definition_versions
        WHERE definition_id = ? AND is_current = 1
        """,
        (definition_id,)
    ).fetchone()

    if not current_version:
        flash("This measurement does not have a current version.")
        return redirect(
            url_for("main.manage_measurements", return_to=return_to)
        )

    category_aliases = {
        "Medication & Preventive Care":
            "Medication & Preventative Care"
    }

    def normalize_category(category):
        category = category.strip()
        return category_aliases.get(category, category)

    available_categories = list(DEFAULT_SUBCATEGORIES.keys())

    custom_categories = db.execute(
        """
        SELECT DISTINCT ptc.category_name
        FROM pet_tracking_categories ptc
        JOIN pets p ON p.id = ptc.pet_id
        WHERE p.user_id = ?
        ORDER BY ptc.category_name
        """,
        (session["user_id"],)
    ).fetchall()

    for row in custom_categories:
        category = normalize_category(row["category_name"])

        if category and category not in available_categories:
            available_categories.append(category)

    existing_applicability = db.execute(
        """
        SELECT record_type, category_name
        FROM measurement_applicability
        WHERE definition_id = ?
        """,
        (definition_id,)
    ).fetchall()

    selected_record_types = list({
        row["record_type"] for row in existing_applicability
    })

    selected_activity_categories = [
        normalize_category(row["category_name"])
        for row in existing_applicability
        if row["record_type"] == "activity"
    ]

    selected_observation_categories = [
        normalize_category(row["category_name"])
        for row in existing_applicability
        if row["record_type"] == "observation"
    ]

    # Preserve compatibility with definitions created before
    # category-specific applicability was introduced.
    if not existing_applicability:
        selected_record_types = (
            ["activity", "observation"]
            if definition["availability"] == "both"
            else [definition["availability"]]
        )

    name = definition["name"]
    measurement_type = current_version["measurement_type"]
    unit = current_version["unit"] or ""

    if request.method == "POST":
        name = request.form.get("name", "").strip()
        measurement_type = request.form.get(
            "measurement_type", ""
        ).strip()
        unit = request.form.get("unit", "").strip()

        selected_record_types = request.form.getlist("record_types")

        selected_activity_categories = list(dict.fromkeys(
            normalize_category(category)
            for category in request.form.getlist("activity_categories")
        ))

        selected_observation_categories = list(dict.fromkeys(
            normalize_category(category)
            for category in request.form.getlist("observation_categories")
        ))

        valid_record_types = {"activity", "observation"}

        error = None

        if (
            not selected_record_types
            or any(
                record_type not in valid_record_types
                for record_type in selected_record_types
            )
        ):
            error = "Please select at least one record type."

        elif not name or len(name) > 100:
            error = (
                "Please enter a measurement name "
                "(100 characters or fewer)."
            )

        elif measurement_type not in ("numeric", "rating"):
            error = "Please select a valid measurement type."

        elif (
            "activity" in selected_record_types
            and not selected_activity_categories
        ):
            error = (
                "Please select at least one Care Activity category."
            )

        elif (
            "observation" in selected_record_types
            and not selected_observation_categories
        ):
            error = (
                "Please select at least one Wellness Observation category."
            )

        elif any(
            category not in available_categories
            for category in (
                selected_activity_categories
                + selected_observation_categories
            )
        ):
            error = "Please select valid tracking categories."

        if error:
            flash(error)

        else:
            duplicate = db.execute(
                """
                SELECT id
                FROM measurement_definitions
                WHERE user_id = ?
                    AND LOWER(name) = LOWER(?)
                    AND id != ?
                """,
                (session["user_id"], name, definition_id)
            ).fetchone()

            if duplicate:
                flash("You already have a measurement with that name.")

            else:
                if measurement_type == "rating":
                    unit = None
                    rating_labels = current_version["rating_labels"] or json.dumps([
                        "Very low",
                        "Low",
                        "Moderate",
                        "High",
                        "Very high"
                    ])
                else:
                    rating_labels = None
                    unit = unit or None

                old_name = definition["name"]
                old_type = current_version["measurement_type"]
                old_unit = current_version["unit"]

                definition_changed = (
                    name != old_name
                    or measurement_type != old_type
                    or unit != old_unit
                )

                if definition_changed:
                    next_version = db.execute(
                        """
                        SELECT COALESCE(MAX(version_number), 0) + 1
                        FROM measurement_definition_versions
                        WHERE definition_id = ?
                        """,
                        (definition_id,)
                    ).fetchone()[0]

                    db.execute(
                        """
                        UPDATE measurement_definition_versions
                        SET is_current = 0
                        WHERE definition_id = ? AND is_current = 1
                        """,
                        (definition_id,)
                    )

                    db.execute(
                        """
                        INSERT INTO measurement_definition_versions
                        (
                            definition_id,
                            version_number,
                            measurement_type,
                            unit,
                            rating_labels,
                            is_current
                        )
                        VALUES (?, ?, ?, ?, ?, 1)
                        """,
                        (
                            definition_id,
                            next_version,
                            measurement_type,
                            unit,
                            rating_labels
                        )
                    )

                db.execute(
                    """
                    UPDATE measurement_definitions
                    SET name = ?,
                        availability = ?,
                        updated_at = CURRENT_TIMESTAMP
                    WHERE id = ? AND user_id = ?
                    """,
                    (
                        name,
                        (
                            "both"
                            if len(selected_record_types) == 2
                            else selected_record_types[0]
                        ),
                        definition_id,
                        session["user_id"]
                    )
                )

                db.execute(
                    """
                    DELETE FROM measurement_applicability
                    WHERE definition_id = ?
                    """,
                    (definition_id,)
                )

                applicability_entries = []

                if "activity" in selected_record_types:
                    applicability_entries.extend(
                        [
                            (definition_id, "activity", category)
                            for category in selected_activity_categories
                        ]
                    )

                if "observation" in selected_record_types:
                    applicability_entries.extend(
                        [
                            (definition_id, "observation", category)
                            for category in selected_observation_categories
                        ]
                    )

                db.executemany(
                    """
                    INSERT INTO measurement_applicability
                    (definition_id, record_type, category_name)
                    VALUES (?, ?, ?)
                    """,
                    applicability_entries
                )

                db.commit()

                flash("Measurement updated successfully.")
                return redirect(
                    url_for(
                        "main.manage_measurements",
                        return_to=return_to
                    )
                )

    return render_template(
        "edit_measurement_definition.html",
        definition=definition,
        current_version=current_version,
        available_categories=available_categories,
        selected_record_types=selected_record_types,
        selected_activity_categories=selected_activity_categories,
        selected_observation_categories=selected_observation_categories,
        name=name,
        measurement_type=measurement_type,
        unit=unit,
        return_to=return_to
    )


@main.route("/activities")
@login_required
def view_activities():
    db = get_db()
    user_id = session["user_id"]

    conditions = ["pets.user_id = ?"]
    params = [user_id]

    requested_pet_ids = (
        request.args.getlist("pet_ids")
        or request.args.getlist("pet_id")
    )

    selected_pet_ids = []

    if requested_pet_ids:
        for pet_id in requested_pet_ids:
            try:
                pet_id = int(pet_id)
                if pet_id not in selected_pet_ids:
                    selected_pet_ids.append(pet_id)
            except (TypeError, ValueError):
                continue

        if selected_pet_ids:
            placeholders = ",".join("?" for _ in selected_pet_ids)
            conditions.append(
                f"care_activities.pet_id IN ({placeholders})"
            )
            params.extend(selected_pet_ids)
        else:
            conditions.append("1 = 0")

    category = (
        request.args.get("category")
        or request.args.get("activity_type", "")
    ).strip()

    if category:
        conditions.append("care_activities.activity_type = ?")
        params.append(category)

    subcategory = request.args.get("subcategory", "").strip()

    if subcategory == "Uncategorized":
        conditions.append("""
            (
                care_activities.subcategory IS NULL
                OR TRIM(care_activities.subcategory) = ''
            )
        """)
    elif subcategory:
        conditions.append("care_activities.subcategory = ?")
        params.append(subcategory)

    start_date = request.args.get("start_date", "").strip()
    end_date = request.args.get("end_date", "").strip()

    if start_date:
        try:
            date.fromisoformat(start_date)
            conditions.append("care_activities.activity_date >= ?")
            params.append(start_date)
        except ValueError:
            start_date = ""

    if end_date:
        try:
            date.fromisoformat(end_date)
            conditions.append("care_activities.activity_date <= ?")
            params.append(end_date)
        except ValueError:
            end_date = ""

    where_clause = " AND ".join(conditions)

    activities = db.execute(
        f"""
        SELECT care_activities.*, pets.name AS pet_name
        FROM care_activities
        JOIN pets ON care_activities.pet_id = pets.id
        WHERE {where_clause}
        ORDER BY activity_date DESC, care_activities.id DESC
        """,
        params
    ).fetchall()

    activity_list = []

    for activity in activities:
        activity_data = dict(activity)

        measurements = db.execute(
            """
            SELECT *
            FROM activity_measurements
            WHERE activity_id = ?
            ORDER BY id
            """,
            (activity["id"],)
        ).fetchall()

        activity_data["measurements"] = measurements
        activity_list.append(activity_data)

    # Preserve the Analytics pet and date selections.
    analytics_url = url_for(
        "main.analytics",
        pet_ids=selected_pet_ids,
        date_range=request.args.get("date_range", "all_time"),
        filter_applied=request.args.get("filter_applied", "1")
    )

    return render_template(
        "activities.html",
        activities=activity_list,
        selected_pet_ids=selected_pet_ids,
        selected_category=category,
        selected_subcategory=subcategory,
        start_date=start_date,
        end_date=end_date,
        analytics_url=analytics_url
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

    if activity["activity_type"] not in pet_categories:
        pet_categories.append(activity["activity_type"])

    category_aliases = {
        "Cleaning & Hygiene": "Cleaning & Habitat Maintenance",
        "Supply Tracking": "Supplies & Product Tracking",
        "Medication & Preventive Care": "Medication & Preventative Care"
    }

    custom_subcategories = db.execute("""
        SELECT category_name, subcategory_name
        FROM user_subcategories
        WHERE user_id = ? AND record_type = 'activity'
        ORDER BY subcategory_name
    """, (session["user_id"],)).fetchall()

    subcategory_options = {}

    for category in pet_categories:
        canonical_category = category_aliases.get(
            category, category
        )

        options = list(
            DEFAULT_SUBCATEGORIES.get(
                canonical_category, {}
            ).get("activity", [])
        )

        for custom in custom_subcategories:
            if custom["category_name"] in (
                category, canonical_category
            ):
                if custom["subcategory_name"] not in options:
                    options.append(custom["subcategory_name"])

        subcategory_options[category] = options

    existing_subcategory = activity["subcategory"]

    if (
        existing_subcategory
        and existing_subcategory not in
        subcategory_options.get(activity["activity_type"], [])
    ):
        subcategory_options.setdefault(
            activity["activity_type"], []
        ).append(existing_subcategory)

    if request.method == "POST":
        title = request.form.get("title", "").strip()
        activity_type = request.form.get("activity_type", "").strip()
        subcategory = request.form.get("subcategory", "").strip() or None
        activity_date = request.form.get("activity_date", "").strip()
        notes = request.form.get("notes", "").strip()
        is_important = (
            1 if request.form.get("is_important") == "1" else 0
        )

        if len(title) > 100:
            flash("Activity titles must be 100 characters or fewer.")
            return redirect(
                url_for("main.edit_activity", activity_id=activity_id)
            )

        if activity_type not in pet_categories:
            flash("Please select a valid tracking category for this pet.")
            return redirect(
                url_for("main.edit_activity", activity_id=activity_id)
            )

        allowed_subcategories = subcategory_options.get(
            activity_type, []
        )

        if (
            subcategory
            and subcategory not in allowed_subcategories
        ):
            flash("Please select a valid subcategory.")
            return redirect(
                url_for("main.edit_activity", activity_id=activity_id)
            )

        if not activity_date:
            flash("Please enter an activity date.")
            return redirect(
                url_for("main.edit_activity", activity_id=activity_id)
            )

        measurement_ids = request.form.getlist("measurement_id[]")
        version_ids = request.form.getlist("measurement_version_id[]")
        measurement_values = request.form.getlist("measurement_value[]")
        measurement_labels = request.form.getlist("measurement_label[]")

        if not (
            len(measurement_ids) == len(version_ids)
            == len(measurement_values) == len(measurement_labels)
        ):
            flash("Please check your measurement entries and try again.")
            return redirect(
                url_for("main.edit_activity", activity_id=activity_id)
            )

        validated_measurements = []
        submitted_existing_ids = []

        for measurement_id, version_id, value, label in zip(
            measurement_ids,
            version_ids,
            measurement_values,
            measurement_labels
        ):
            label = label.strip()

            if len(label) > 100:
                flash("Measurement labels must be 100 characters or fewer.")
                return redirect(
                    url_for("main.edit_activity", activity_id=activity_id)
                )

            existing_measurement = None

            if measurement_id:
                try:
                    measurement_id = int(measurement_id)
                except (TypeError, ValueError):
                    flash("Invalid measurement entry.")
                    return redirect(
                        url_for("main.edit_activity", activity_id=activity_id)
                    )

                if measurement_id in submitted_existing_ids:
                    flash("Duplicate measurement entry.")
                    return redirect(
                        url_for("main.edit_activity", activity_id=activity_id)
                    )

                existing_measurement = db.execute("""
                    SELECT *
                    FROM activity_measurements
                    WHERE id = ? AND activity_id = ?
                """, (measurement_id, activity_id)).fetchone()

                if not existing_measurement:
                    flash("One of the measurements could not be found.")
                    return redirect(
                        url_for("main.edit_activity", activity_id=activity_id)
                    )

                submitted_existing_ids.append(measurement_id)

                measurement_type = existing_measurement["measurement_type"]

            else:
                try:
                    version_id = int(version_id)
                except (TypeError, ValueError):
                    flash("Please select a valid measurement.")
                    return redirect(
                        url_for("main.edit_activity", activity_id=activity_id)
                    )

                definition = db.execute("""
                    SELECT
                        d.name,
                        v.id AS version_id,
                        v.measurement_type,
                        v.unit,
                        v.rating_labels
                    FROM measurement_definitions d
                    JOIN measurement_definition_versions v
                        ON d.id = v.definition_id
                    WHERE v.id = ?
                        AND d.user_id = ?
                        AND d.is_active = 1
                        AND v.is_current = 1
                """, (version_id, session["user_id"])).fetchone()

                if not definition:
                    flash("One of your selected measurements is unavailable.")
                    return redirect(
                        url_for("main.edit_activity", activity_id=activity_id)
                    )

                measurement_type = definition["measurement_type"]

            numeric_value = None
            rating_value = None

            if measurement_type == "numeric":
                try:
                    numeric_value = float(value)
                except (TypeError, ValueError):
                    flash("Please enter a valid numerical measurement.")
                    return redirect(
                        url_for("main.edit_activity", activity_id=activity_id)
                    )

                if not math.isfinite(numeric_value):
                    flash("Please enter a finite numerical measurement.")
                    return redirect(
                        url_for("main.edit_activity", activity_id=activity_id)
                    )

            elif measurement_type == "rating":
                try:
                    rating_value = int(value)
                except (TypeError, ValueError):
                    flash("Please select a valid rating.")
                    return redirect(
                        url_for("main.edit_activity", activity_id=activity_id)
                    )

                if rating_value not in range(1, 6):
                    flash("Ratings must be between 1 and 5.")
                    return redirect(
                        url_for("main.edit_activity", activity_id=activity_id)
                    )

            else:
                flash("Invalid measurement type.")
                return redirect(
                    url_for("main.edit_activity", activity_id=activity_id)
                )

            validated_measurements.append({
                "existing_id": measurement_id if existing_measurement else None,
                "version_id": (
                    existing_measurement["definition_version_id"]
                    if existing_measurement else definition["version_id"]
                ),
                "name": (
                    existing_measurement["measurement_name"]
                    if existing_measurement else definition["name"]
                ),
                "type": measurement_type,
                "unit": (
                    existing_measurement["unit"]
                    if existing_measurement else definition["unit"]
                ),
                "rating_labels": (
                    existing_measurement["rating_labels"]
                    if existing_measurement else definition["rating_labels"]
                ),
                "numeric_value": numeric_value,
                "rating_value": rating_value,
                "label": label or None
            })

        db.execute("""
            UPDATE care_activities
            SET title = ?,
                activity_type = ?,
                subcategory = ?,
                activity_date = ?,
                notes = ?,
                is_important = ?
            WHERE id = ?
        """, (
            title,
            activity_type,
            subcategory,
            activity_date,
            notes,
            is_important,
            activity_id
        ))

        if title:
            db.execute("""
                INSERT OR IGNORE INTO saved_titles
                (user_id, title, record_type, category)
                VALUES (?, ?, 'activity', ?)
            """, (session["user_id"], title, activity_type))

        if submitted_existing_ids:
            placeholders = ",".join("?" for _ in submitted_existing_ids)

            db.execute(f"""
                DELETE FROM activity_measurements
                WHERE activity_id = ?
                AND id NOT IN ({placeholders})
            """, (activity_id, *submitted_existing_ids))
        else:
            db.execute("""
                DELETE FROM activity_measurements
                WHERE activity_id = ?
            """, (activity_id,))

        for measurement in validated_measurements:
            if measurement["existing_id"]:
                db.execute("""
                    UPDATE activity_measurements
                    SET numeric_value = ?,
                        rating_value = ?,
                        measurement_label = ?
                    WHERE id = ? AND activity_id = ?
                """, (
                    measurement["numeric_value"],
                    measurement["rating_value"],
                    measurement["label"],
                    measurement["existing_id"],
                    activity_id
                ))
            else:
                db.execute("""
                    INSERT INTO activity_measurements (
                        activity_id,
                        definition_version_id,
                        measurement_name,
                        measurement_type,
                        numeric_value,
                        unit,
                        rating_value,
                        rating_labels,
                        measurement_label
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    activity_id,
                    measurement["version_id"],
                    measurement["name"],
                    measurement["type"],
                    measurement["numeric_value"],
                    measurement["unit"],
                    measurement["rating_value"],
                    measurement["rating_labels"],
                    measurement["label"]
                ))

        db.commit()

        flash("Care activity updated successfully!")
        return redirect(url_for("main.view_activities"))

    existing_measurements = db.execute("""
        SELECT *
        FROM activity_measurements
        WHERE activity_id = ?
        ORDER BY id
    """, (activity_id,)).fetchall()

    measurement_definitions = db.execute("""
        SELECT
            d.id,
            d.name,
            v.id AS version_id,
            v.measurement_type,
            v.unit,
            v.rating_labels
        FROM measurement_definitions d
        JOIN measurement_definition_versions v
            ON d.id = v.definition_id
        WHERE d.user_id = ?
            AND d.is_active = 1
            AND d.availability IN ('activity', 'both')
            AND v.is_current = 1
        ORDER BY d.name
    """, (session["user_id"],)).fetchall()

    return render_template(
        "edit_activity.html",
        activity=activity,
        pet_categories=pet_categories,
        subcategory_options=subcategory_options,
        existing_measurements=existing_measurements,
        measurement_definitions=[
            dict(definition) for definition in measurement_definitions
        ]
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

    category_aliases = {
        "Cleaning & Hygiene": "Cleaning & Habitat Maintenance",
        "Supply Tracking": "Supplies & Product Tracking",
        "Medication & Preventive Care": "Medication & Preventative Care",
    }

    def normalize_category(category):
        return category_aliases.get(category.strip(), category.strip())

    if request.method == "POST":
        pet_id = request.form.get("pet_id")
        observation_date = request.form.get("observation_date", "").strip()
        category = request.form.get("category", "").strip()
        subcategory = request.form.get("subcategory", "").strip()
        new_subcategory = request.form.get("new_subcategory", "").strip()
        title = request.form.get("title", "").strip()
        description = request.form.get("description", "").strip()
        is_important = 1 if request.form.get("is_important") == "1" else 0

        pet = db.execute(
            """
            SELECT id, weight_unit
            FROM pets
            WHERE id = ? AND user_id = ?
            """,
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

        normalized_category = normalize_category(category)

        default_options = (
            DEFAULT_SUBCATEGORIES
            .get(normalized_category, {})
            .get("observation", [])
        )

        if new_subcategory:
            if default_options:
                flash(
                    "New subcategories can only be created for custom tracking categories."
                )
                return redirect(url_for("main.add_observation"))

            if len(new_subcategory) > 100:
                flash("Subcategory names must be 100 characters or fewer.")
                return redirect(url_for("main.add_observation"))

            existing_custom = db.execute(
                """
                SELECT id
                FROM user_subcategories
                WHERE user_id = ?
                    AND category_name = ?
                    AND record_type = 'observation'
                    AND LOWER(subcategory_name) = LOWER(?)
                """,
                (
                    session["user_id"],
                    category,
                    new_subcategory
                )
            ).fetchone()

            if existing_custom:
                flash(
                    "That custom subcategory already exists. Please select it from the dropdown."
                )
                return redirect(url_for("main.add_observation"))

            db.execute(
                """
                INSERT INTO user_subcategories (
                    user_id,
                    category_name,
                    record_type,
                    subcategory_name
                )
                VALUES (?, ?, 'observation', ?)
                """,
                (
                    session["user_id"],
                    category,
                    new_subcategory
                )
            )

            subcategory = new_subcategory

        elif subcategory:
            custom_options = db.execute(
                """
                SELECT subcategory_name
                FROM user_subcategories
                WHERE user_id = ?
                    AND category_name = ?
                    AND record_type = 'observation'
                """,
                (session["user_id"], category)
            ).fetchall()

            valid_subcategories = default_options + [
                item["subcategory_name"] for item in custom_options
            ]

            if subcategory not in valid_subcategories:
                flash("Please select a valid observation subcategory.")
                return redirect(url_for("main.add_observation"))

        else:
            subcategory = None

        if not observation_date or not description:
            flash("Please complete all required fields.")
            return redirect(url_for("main.add_observation"))

        if len(title) > 100:
            flash("Observation titles must be 100 characters or fewer.")
            return redirect(url_for("main.add_observation"))

        version_ids = request.form.getlist("measurement_version_id[]")
        measurement_values = request.form.getlist("measurement_value[]")
        measurement_labels = request.form.getlist("measurement_label[]")

        if not (
            len(version_ids) == len(measurement_values)
            == len(measurement_labels)
        ):
            flash("Please check your measurement entries and try again.")
            return redirect(url_for("main.add_observation"))

        validated_measurements = []

        for version_id, value, label in zip(
            version_ids, measurement_values, measurement_labels
        ):
            label = label.strip()

            if len(label) > 100:
                flash("Measurement labels must be 100 characters or fewer.")
                return redirect(url_for("main.add_observation"))

            try:
                version_id = int(version_id)
            except (TypeError, ValueError):
                flash("Please select a valid measurement.")
                return redirect(url_for("main.add_observation"))

            definition = db.execute(
                """
                SELECT
                    d.id AS definition_id,
                    d.name,
                    d.availability,
                    v.id AS version_id,
                    v.measurement_type,
                    v.unit,
                    v.rating_labels
                FROM measurement_definitions d
                JOIN measurement_definition_versions v
                    ON d.id = v.definition_id
                WHERE v.id = ?
                    AND d.user_id = ?
                    AND d.is_active = 1
                    AND v.is_current = 1
                """,
                (version_id, session["user_id"])
            ).fetchone()

            if not definition:
                flash("One of your selected measurements is no longer available.")
                return redirect(url_for("main.add_observation"))

            applicability = db.execute(
                """
                SELECT record_type, category_name
                FROM measurement_applicability
                WHERE definition_id = ?
                """,
                (definition["definition_id"],)
            ).fetchall()

            if applicability:
                allowed_categories = {
                    normalize_category(row["category_name"])
                    for row in applicability
                    if row["record_type"] == "observation"
                }

                if normalized_category not in allowed_categories:
                    flash(
                        "One of your selected measurements does not apply "
                        "to this observation category."
                    )
                    return redirect(url_for("main.add_observation"))

            elif definition["availability"] not in ("observation", "both"):
                flash(
                    "One of your selected measurements is not available for wellness observations."
                )
                return redirect(url_for("main.add_observation"))

            numeric_value = None
            rating_value = None

            if definition["measurement_type"] == "numeric":
                try:
                    numeric_value = float(value)
                except (TypeError, ValueError):
                    flash("Please enter a valid numerical measurement.")
                    return redirect(url_for("main.add_observation"))

                if not math.isfinite(numeric_value):
                    flash("Please enter a finite numerical measurement.")
                    return redirect(url_for("main.add_observation"))

            elif definition["measurement_type"] == "rating":
                try:
                    rating_value = int(value)
                except (TypeError, ValueError):
                    flash("Please select a valid rating.")
                    return redirect(url_for("main.add_observation"))

                if rating_value not in range(1, 6):
                    flash("Ratings must be between 1 and 5.")
                    return redirect(url_for("main.add_observation"))

            else:
                flash("Invalid measurement type.")
                return redirect(url_for("main.add_observation"))

            measurement_unit = definition["unit"]

            if definition["name"].strip().casefold() == "weight":
                if normalized_category != "Weight & Measurements":
                    flash(
                        "Weight can only be recorded under Weight & Measurements."
                    )
                    return redirect(url_for("main.add_observation"))

                measurement_unit = pet["weight_unit"]

            validated_measurements.append({
                "version_id": definition["version_id"],
                "name": definition["name"],
                "type": definition["measurement_type"],
                "unit": measurement_unit,
                "rating_labels": definition["rating_labels"],
                "numeric_value": numeric_value,
                "rating_value": rating_value,
                "label": label or None
            })

        cursor = db.execute(
            """
            INSERT INTO wellness_observations
            (
                pet_id,
                observation_date,
                category,
                subcategory,
                title,
                description,
                is_important
            )
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                pet_id,
                observation_date,
                category,
                subcategory,
                title,
                description,
                is_important
            )
        )

        observation_id = cursor.lastrowid

        if title:
            db.execute(
                """
                INSERT OR IGNORE INTO saved_titles
                (user_id, title, record_type, category)
                VALUES (?, ?, 'observation', ?)
                """,
                (session["user_id"], title, category)
            )

        for measurement in validated_measurements:
            db.execute(
                """
                INSERT INTO observation_measurements (
                    observation_id,
                    definition_version_id,
                    measurement_name,
                    measurement_type,
                    numeric_value,
                    unit,
                    rating_value,
                    rating_labels,
                    measurement_label
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    observation_id,
                    measurement["version_id"],
                    measurement["name"],
                    measurement["type"],
                    measurement["numeric_value"],
                    measurement["unit"],
                    measurement["rating_value"],
                    measurement["rating_labels"],
                    measurement["label"]
                )
            )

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

    saved_titles = db.execute(
        """
        SELECT title, category
        FROM saved_titles
        WHERE user_id = ? AND record_type = 'observation'
        ORDER BY title
        """,
        (session["user_id"],)
    ).fetchall()

    titles_by_category = {}

    for saved_title in saved_titles:
        category = saved_title["category"]
        titles_by_category.setdefault(category, []).append(
            saved_title["title"]
        )

    weight_definition = db.execute(
        """
        SELECT d.id
        FROM measurement_definitions d
        JOIN measurement_definition_versions v
            ON d.id = v.definition_id
        WHERE d.user_id = ?
            AND LOWER(TRIM(d.name)) = 'weight'
            AND d.is_active = 1
            AND v.is_current = 1
            AND v.measurement_type = 'numeric'
        LIMIT 1
        """,
        (session["user_id"],)
    ).fetchone()

    if weight_definition is None:
        cursor = db.execute(
            """
            INSERT INTO measurement_definitions
            (user_id, name, availability)
            VALUES (?, 'Weight', 'both')
            """,
            (session["user_id"],)
        )

        definition_id = cursor.lastrowid

        db.execute(
            """
            INSERT INTO measurement_definition_versions
            (definition_id, version_number, measurement_type, unit)
            VALUES (?, 1, 'numeric', NULL)
            """,
            (definition_id,)
        )

        db.execute(
            """
            INSERT INTO measurement_applicability
            (definition_id, record_type, category_name)
            VALUES (?, 'observation', 'Weight & Measurements')
            """,
            (definition_id,)
        )

    else:
        existing_applicability = db.execute(
            """
            SELECT id
            FROM measurement_applicability
            WHERE definition_id = ?
            """,
            (weight_definition["id"],)
        ).fetchall()

        if not existing_applicability:
            db.execute(
                """
                INSERT INTO measurement_applicability
                (definition_id, record_type, category_name)
                VALUES (?, 'observation', 'Weight & Measurements')
                """,
                (weight_definition["id"],)
            )

    measurement_rows = db.execute(
        """
        SELECT
            d.id,
            d.name,
            d.availability,
            v.id AS version_id,
            v.measurement_type,
            v.unit,
            v.rating_labels
        FROM measurement_definitions d
        JOIN measurement_definition_versions v
            ON d.id = v.definition_id
        WHERE d.user_id = ?
            AND d.is_active = 1
            AND v.is_current = 1
        ORDER BY d.name
        """,
        (session["user_id"],)
    ).fetchall()

    measurement_definitions = []

    for definition in measurement_rows:
        definition_data = dict(definition)

        applicability = db.execute(
            """
            SELECT category_name
            FROM measurement_applicability
            WHERE definition_id = ?
                AND record_type = 'observation'
            ORDER BY category_name
            """,
            (definition["id"],)
        ).fetchall()

        all_applicability = db.execute(
            """
            SELECT id
            FROM measurement_applicability
            WHERE definition_id = ?
            """,
            (definition["id"],)
        ).fetchall()

        definition_data["categories"] = [
            normalize_category(row["category_name"])
            for row in applicability
        ]

        definition_data["legacy"] = len(all_applicability) == 0

        measurement_definitions.append(definition_data)

    custom_subcategories = db.execute(
        """
        SELECT category_name, subcategory_name
        FROM user_subcategories
        WHERE user_id = ? AND record_type = 'observation'
        ORDER BY subcategory_name
        """,
        (session["user_id"],)
    ).fetchall()

    subcategory_options = {}

    for category_name, category_data in DEFAULT_SUBCATEGORIES.items():
        subcategory_options[category_name] = list(
            category_data.get("observation", [])
        )

    categories_with_predefined_subcategories = []

    for pet_category_list in pet_categories.values():
        for category_name in pet_category_list:
            default_category = normalize_category(category_name)

            default_options = (
                DEFAULT_SUBCATEGORIES
                .get(default_category, {})
                .get("observation", [])
            )

            subcategory_options[category_name] = list(default_options)

            if default_options:
                categories_with_predefined_subcategories.append(
                    category_name
                )

    for item in custom_subcategories:
        category_name = item["category_name"]
        subcategory_options.setdefault(category_name, [])

        if item["subcategory_name"] not in subcategory_options[category_name]:
            subcategory_options[category_name].append(
                item["subcategory_name"]
            )

    return render_template(
        "add_observation.html",
        pets=pets,
        pet_categories=pet_categories,
        saved_titles=titles_by_category,
        subcategory_options=subcategory_options,
        categories_with_predefined_subcategories=(
            categories_with_predefined_subcategories
        ),
        measurement_definitions=measurement_definitions
    )


@main.route("/goals/add", methods=["GET", "POST"])
@login_required
def add_goal():
    db = get_db()
    user_id = session["user_id"]
    today = date.today().isoformat()

    category_aliases = {
        "Cleaning & Hygiene": "Cleaning & Habitat Maintenance",
        "Supply Tracking": "Supplies & Product Tracking",
        "Medication & Preventive Care": "Medication & Preventative Care",
    }

    def normalize_category(category):
        return category_aliases.get(category.strip(), category.strip())

    pets = db.execute(
        """
        SELECT id, name
        FROM pets
        WHERE user_id = ?
        ORDER BY name
        """,
        (user_id,)
    ).fetchall()

    if not pets:
        flash("Please add a pet profile before creating a goal.")
        return redirect(url_for("main.home"))

    if request.method == "POST":
        try:
            pet_id = int(request.form.get("pet_id", ""))
        except (TypeError, ValueError):
            flash("Please select a valid pet.")
            return redirect(url_for("main.add_goal"))

        record_type = request.form.get("record_type", "").strip()
        category = request.form.get("category", "").strip()
        subcategory = request.form.get("subcategory", "").strip()
        frequency = request.form.get("frequency", "").strip()
        target_value = request.form.get("target_count", "").strip()
        start_date = request.form.get("start_date", "").strip()
        end_date = request.form.get("end_date", "").strip()

        pet = db.execute(
            """
            SELECT id
            FROM pets
            WHERE id = ? AND user_id = ?
            """,
            (pet_id, user_id)
        ).fetchone()

        if not pet:
            flash("Please select one of your pets.")
            return redirect(url_for("main.add_goal"))

        if record_type not in ("activity", "observation"):
            flash("Please select a valid record type.")
            return redirect(url_for("main.add_goal"))

        if frequency not in ("weekly", "monthly"):
            flash("Please select a weekly or monthly frequency.")
            return redirect(url_for("main.add_goal"))

        try:
            target_count = int(target_value)
            if target_count <= 0:
                raise ValueError
        except (TypeError, ValueError):
            flash("The goal target must be a positive whole number.")
            return redirect(url_for("main.add_goal"))

        try:
            date.fromisoformat(start_date)
            if end_date:
                date.fromisoformat(end_date)
                if end_date < start_date:
                    raise ValueError
        except (TypeError, ValueError):
            flash("Please enter valid goal dates. The end date cannot be before the start date.")
            return redirect(url_for("main.add_goal"))

        valid_category = db.execute(
            """
            SELECT id
            FROM pet_tracking_categories
            WHERE pet_id = ? AND category_name = ?
            """,
            (pet_id, category)
        ).fetchone()

        if not valid_category:
            flash("Please select a valid tracking category for this pet.")
            return redirect(url_for("main.add_goal"))

        normalized_category = normalize_category(category)

        default_options = (
            DEFAULT_SUBCATEGORIES
            .get(normalized_category, {})
            .get(record_type, [])
        )

        custom_options = db.execute(
            """
            SELECT subcategory_name
            FROM user_subcategories
            WHERE user_id = ?
                AND category_name = ?
                AND record_type = ?
            """,
            (user_id, category, record_type)
        ).fetchall()

        valid_subcategories = default_options + [
            item["subcategory_name"] for item in custom_options
        ]

        if subcategory and subcategory not in valid_subcategories:
            flash("Please select a valid subcategory.")
            return redirect(url_for("main.add_goal"))

        db.execute(
            """
            INSERT INTO care_goals (
                pet_id,
                record_type,
                category,
                subcategory,
                frequency,
                target_count,
                start_date,
                end_date
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                pet_id,
                record_type,
                category,
                subcategory or None,
                frequency,
                target_count,
                start_date,
                end_date or None
            )
        )

        db.commit()

        return redirect(url_for("main.analytics"))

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
            item["category_name"] for item in categories
        ]

    subcategory_options = {}

    for record_type in ("activity", "observation"):
        subcategory_options[record_type] = {}

        for categories in pet_categories.values():
            for category in categories:
                if category in subcategory_options[record_type]:
                    continue

                normalized_category = normalize_category(category)

                default_options = (
                    DEFAULT_SUBCATEGORIES
                    .get(normalized_category, {})
                    .get(record_type, [])
                )

                custom_options = db.execute(
                    """
                    SELECT subcategory_name
                    FROM user_subcategories
                    WHERE user_id = ?
                        AND category_name = ?
                        AND record_type = ?
                    ORDER BY subcategory_name
                    """,
                    (user_id, category, record_type)
                ).fetchall()

                subcategory_options[record_type][category] = (
                    default_options
                    + [item["subcategory_name"] for item in custom_options]
                )

    return render_template(
        "add_goal.html",
        pets=pets,
        pet_categories=pet_categories,
        subcategory_options=subcategory_options,
        today=today
    )


@main.route("/goals/<int:goal_id>/edit", methods=["GET", "POST"])
@login_required
def edit_goal(goal_id):
    db = get_db()
    user_id = session["user_id"]

    category_aliases = {
        "Cleaning & Hygiene": "Cleaning & Habitat Maintenance",
        "Supply Tracking": "Supplies & Product Tracking",
        "Medication & Preventive Care": "Medication & Preventative Care",
    }

    def normalize_category(category):
        return category_aliases.get(category.strip(), category.strip())

    goal = db.execute(
        """
        SELECT care_goals.*
        FROM care_goals
        JOIN pets ON care_goals.pet_id = pets.id
        WHERE care_goals.id = ?
            AND pets.user_id = ?
        """,
        (goal_id, user_id)
    ).fetchone()

    if not goal:
        flash("Care goal not found.")
        return redirect(url_for("main.analytics"))

    pets = db.execute(
        """
        SELECT id, name
        FROM pets
        WHERE user_id = ?
        ORDER BY name
        """,
        (user_id,)
    ).fetchall()

    if request.method == "POST":
        try:
            pet_id = int(request.form.get("pet_id", ""))
        except (TypeError, ValueError):
            flash("Please select a valid pet.")
            return redirect(url_for("main.edit_goal", goal_id=goal_id))

        record_type = request.form.get("record_type", "").strip()
        category = request.form.get("category", "").strip()
        subcategory = request.form.get("subcategory", "").strip()
        frequency = request.form.get("frequency", "").strip()
        target_value = request.form.get("target_count", "").strip()
        start_date = request.form.get("start_date", "").strip()
        end_date = request.form.get("end_date", "").strip()

        pet = db.execute(
            """
            SELECT id
            FROM pets
            WHERE id = ? AND user_id = ?
            """,
            (pet_id, user_id)
        ).fetchone()

        if not pet:
            flash("Please select one of your pets.")
            return redirect(url_for("main.edit_goal", goal_id=goal_id))

        if record_type not in ("activity", "observation"):
            flash("Please select a valid record type.")
            return redirect(url_for("main.edit_goal", goal_id=goal_id))

        if frequency not in ("weekly", "monthly"):
            flash("Please select a weekly or monthly frequency.")
            return redirect(url_for("main.edit_goal", goal_id=goal_id))

        try:
            target_count = int(target_value)
            if target_count <= 0:
                raise ValueError
        except (TypeError, ValueError):
            flash("The goal target must be a positive whole number.")
            return redirect(url_for("main.edit_goal", goal_id=goal_id))

        try:
            date.fromisoformat(start_date)

            if end_date:
                date.fromisoformat(end_date)
                if end_date < start_date:
                    raise ValueError
        except (TypeError, ValueError):
            flash("Please enter valid goal dates. The end date cannot be before the start date.")
            return redirect(url_for("main.edit_goal", goal_id=goal_id))

        valid_category = db.execute(
            """
            SELECT id
            FROM pet_tracking_categories
            WHERE pet_id = ? AND category_name = ?
            """,
            (pet_id, category)
        ).fetchone()

        if not valid_category:
            flash("Please select a valid tracking category for this pet.")
            return redirect(url_for("main.edit_goal", goal_id=goal_id))

        normalized_category = normalize_category(category)

        default_options = (
            DEFAULT_SUBCATEGORIES
            .get(normalized_category, {})
            .get(record_type, [])
        )

        custom_options = db.execute(
            """
            SELECT subcategory_name
            FROM user_subcategories
            WHERE user_id = ?
                AND category_name = ?
                AND record_type = ?
            """,
            (user_id, category, record_type)
        ).fetchall()

        valid_subcategories = default_options + [
            item["subcategory_name"] for item in custom_options
        ]

        if subcategory and subcategory not in valid_subcategories:
            flash("Please select a valid subcategory.")
            return redirect(url_for("main.edit_goal", goal_id=goal_id))

        db.execute(
            """
            UPDATE care_goals
            SET
                pet_id = ?,
                record_type = ?,
                category = ?,
                subcategory = ?,
                frequency = ?,
                target_count = ?,
                start_date = ?,
                end_date = ?,
                updated_at = CURRENT_TIMESTAMP
            WHERE id = ?
            """,
            (
                pet_id,
                record_type,
                category,
                subcategory or None,
                frequency,
                target_count,
                start_date,
                end_date or None,
                goal_id
            )
        )

        db.commit()

        return redirect(url_for("main.analytics"))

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
            item["category_name"] for item in categories
        ]

    subcategory_options = {}

    for record_type in ("activity", "observation"):
        subcategory_options[record_type] = {}

        for categories in pet_categories.values():
            for category in categories:
                if category in subcategory_options[record_type]:
                    continue

                normalized_category = normalize_category(category)

                default_options = (
                    DEFAULT_SUBCATEGORIES
                    .get(normalized_category, {})
                    .get(record_type, [])
                )

                custom_options = db.execute(
                    """
                    SELECT subcategory_name
                    FROM user_subcategories
                    WHERE user_id = ?
                        AND category_name = ?
                        AND record_type = ?
                    ORDER BY subcategory_name
                    """,
                    (user_id, category, record_type)
                ).fetchall()

                subcategory_options[record_type][category] = (
                    default_options
                    + [item["subcategory_name"] for item in custom_options]
                )

    return render_template(
        "edit_goal.html",
        goal=goal,
        pets=pets,
        pet_categories=pet_categories,
        subcategory_options=subcategory_options
    )


@main.route("/goals/<int:goal_id>/deactivate", methods=["POST"])
@login_required
def deactivate_goal(goal_id):
    db = get_db()
    user_id = session["user_id"]

    goal = db.execute(
        """
        SELECT care_goals.id
        FROM care_goals
        JOIN pets ON care_goals.pet_id = pets.id
        WHERE care_goals.id = ?
            AND pets.user_id = ?
        """,
        (goal_id, user_id)
    ).fetchone()

    if not goal:
        flash("Care goal not found.")
        return redirect(url_for("main.analytics"))

    db.execute(
        """
        UPDATE care_goals
        SET
            is_active = 0,
            updated_at = CURRENT_TIMESTAMP
        WHERE id = ?
        """,
        (goal_id,)
    )

    db.commit()

    return redirect(url_for("main.analytics"))


@main.route("/observations")
@login_required
def view_observations():
    db = get_db()
    user_id = session["user_id"]

    raw_pet_ids = request.args.getlist("pet_ids")

    if request.args.get("pet_id"):
        raw_pet_ids.append(request.args.get("pet_id"))

    selected_pet_ids = []

    for pet_id in raw_pet_ids:
        try:
            pet_id = int(pet_id)
            if pet_id not in selected_pet_ids:
                selected_pet_ids.append(pet_id)
        except (TypeError, ValueError):
            continue

    selected_category = (
        request.args.get("category")
        or request.args.get("observation_type")
        or ""
    ).strip()

    selected_subcategory = request.args.get(
        "subcategory", ""
    ).strip()

    # Initialize and validate date filters.
    start_date = request.args.get("start_date", "").strip()
    end_date = request.args.get("end_date", "").strip()

    try:
        if start_date:
            date.fromisoformat(start_date)
    except ValueError:
        start_date = ""

    try:
        if end_date:
            date.fromisoformat(end_date)
    except ValueError:
        end_date = ""

    # Build the query while preserving user ownership restrictions.
    conditions = ["pets.user_id = ?"]
    params = [user_id]

    if selected_pet_ids:
        placeholders = ",".join("?" for _ in selected_pet_ids)
        conditions.append(
            f"wellness_observations.pet_id IN ({placeholders})"
        )
        params.extend(selected_pet_ids)

    if selected_category:
        conditions.append(
            "wellness_observations.category = ?"
        )
        params.append(selected_category)

    if selected_subcategory == "Uncategorized":
        conditions.append("""
            (
                wellness_observations.subcategory IS NULL
                OR TRIM(wellness_observations.subcategory) = ''
            )
        """)
    elif selected_subcategory:
        conditions.append(
            "wellness_observations.subcategory = ?"
        )
        params.append(selected_subcategory)

    if start_date:
        conditions.append(
            "wellness_observations.observation_date >= ?"
        )
        params.append(start_date)

    if end_date:
        conditions.append(
            "wellness_observations.observation_date <= ?"
        )
        params.append(end_date)

    where_clause = " AND ".join(conditions)

    observations = db.execute(f"""
        SELECT
            wellness_observations.*,
            pets.name AS pet_name
        FROM wellness_observations
        JOIN pets ON wellness_observations.pet_id = pets.id
        WHERE {where_clause}
        ORDER BY
            observation_date DESC,
            wellness_observations.id DESC
    """, params).fetchall()

    observations_with_measurements = []

    for observation in observations:
        observation_data = dict(observation)

        measurements = db.execute("""
            SELECT *
            FROM observation_measurements
            WHERE observation_id = ?
            ORDER BY id
        """, (observation["id"],)).fetchall()

        observation_data["measurements"] = measurements
        observations_with_measurements.append(observation_data)

    # Build a return link that preserves the Analytics filters.
    analytics_url = url_for(
        "main.analytics",
        pet_ids=selected_pet_ids,
        date_range=request.args.get("date_range", "all_time"),
        filter_applied=request.args.get("filter_applied", "1")
    )

    return render_template(
        "observations.html",
        observations=observations_with_measurements,
        selected_pet_ids=selected_pet_ids,
        selected_category=selected_category,
        selected_subcategory=selected_subcategory,
        start_date=start_date,
        end_date=end_date,
        analytics_url=analytics_url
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

    if observation["category"] not in pet_categories:
        pet_categories.append(observation["category"])

    category_aliases = {
        "Cleaning & Hygiene": "Cleaning & Habitat Maintenance",
        "Supply Tracking": "Supplies & Product Tracking",
        "Medication & Preventive Care": "Medication & Preventative Care"
    }

    custom_subcategories = db.execute("""
        SELECT category_name, subcategory_name
        FROM user_subcategories
        WHERE user_id = ? AND record_type = 'observation'
        ORDER BY subcategory_name
    """, (session["user_id"],)).fetchall()

    subcategory_options = {}

    for category in pet_categories:
        canonical_category = category_aliases.get(
            category, category
        )

        options = list(
            DEFAULT_SUBCATEGORIES.get(
                canonical_category, {}
            ).get("observation", [])
        )

        for custom in custom_subcategories:
            if custom["category_name"] in (
                category, canonical_category
            ):
                if custom["subcategory_name"] not in options:
                    options.append(custom["subcategory_name"])

        subcategory_options[category] = options

    existing_subcategory = observation["subcategory"]

    if (
        existing_subcategory
        and existing_subcategory not in
        subcategory_options.get(observation["category"], [])
    ):
        subcategory_options.setdefault(
            observation["category"], []
        ).append(existing_subcategory)

    if request.method == "POST":
        observation_date = request.form.get("observation_date", "").strip()
        category = request.form.get("category", "").strip()
        subcategory = request.form.get("subcategory", "").strip() or None
        title = request.form.get("title", "").strip()
        description = request.form.get("description", "").strip()
        is_important = (
            1 if request.form.get("is_important") == "1" else 0
        )

        if len(title) > 100:
            flash("Observation titles must be 100 characters or fewer.")
            return redirect(url_for(
                "main.edit_observation",
                observation_id=observation_id
            ))

        if category not in pet_categories:
            flash("Please select a valid tracking category for this pet.")
            return redirect(url_for(
                "main.edit_observation",
                observation_id=observation_id
            ))

        allowed_subcategories = subcategory_options.get(category, [])

        if (
            subcategory
            and subcategory not in allowed_subcategories
        ):
            flash("Please select a valid subcategory.")
            return redirect(url_for(
                "main.edit_observation",
                observation_id=observation_id
            ))

        if not observation_date or not description:
            flash("Please complete all required fields.")
            return redirect(url_for(
                "main.edit_observation",
                observation_id=observation_id
            ))

        measurement_ids = request.form.getlist("measurement_id[]")
        version_ids = request.form.getlist("measurement_version_id[]")
        measurement_values = request.form.getlist("measurement_value[]")
        measurement_labels = request.form.getlist("measurement_label[]")

        if not (
            len(measurement_ids) == len(version_ids)
            == len(measurement_values) == len(measurement_labels)
        ):
            flash("Please check your measurement entries and try again.")
            return redirect(url_for(
                "main.edit_observation",
                observation_id=observation_id
            ))

        validated_measurements = []
        submitted_existing_ids = []

        for measurement_id, version_id, value, label in zip(
            measurement_ids,
            version_ids,
            measurement_values,
            measurement_labels
        ):
            label = label.strip()

            if len(label) > 100:
                flash("Measurement labels must be 100 characters or fewer.")
                return redirect(url_for(
                    "main.edit_observation",
                    observation_id=observation_id
                ))

            existing_measurement = None

            if measurement_id:
                try:
                    measurement_id = int(measurement_id)
                except (TypeError, ValueError):
                    flash("Invalid measurement entry.")
                    return redirect(url_for(
                        "main.edit_observation",
                        observation_id=observation_id
                    ))

                if measurement_id in submitted_existing_ids:
                    flash("Duplicate measurement entry.")
                    return redirect(url_for(
                        "main.edit_observation",
                        observation_id=observation_id
                    ))

                existing_measurement = db.execute("""
                    SELECT *
                    FROM observation_measurements
                    WHERE id = ? AND observation_id = ?
                """, (measurement_id, observation_id)).fetchone()

                if not existing_measurement:
                    flash("One of the measurements could not be found.")
                    return redirect(url_for(
                        "main.edit_observation",
                        observation_id=observation_id
                    ))

                submitted_existing_ids.append(measurement_id)
                measurement_type = existing_measurement["measurement_type"]

            else:
                try:
                    version_id = int(version_id)
                except (TypeError, ValueError):
                    flash("Please select a valid measurement.")
                    return redirect(url_for(
                        "main.edit_observation",
                        observation_id=observation_id
                    ))

                definition = db.execute("""
                    SELECT
                        d.name,
                        v.id AS version_id,
                        v.measurement_type,
                        v.unit,
                        v.rating_labels
                    FROM measurement_definitions d
                    JOIN measurement_definition_versions v
                        ON d.id = v.definition_id
                    WHERE v.id = ?
                        AND d.user_id = ?
                        AND d.is_active = 1
                        AND v.is_current = 1
                """, (version_id, session["user_id"])).fetchone()

                if not definition:
                    flash("One of your selected measurements is unavailable.")
                    return redirect(url_for(
                        "main.edit_observation",
                        observation_id=observation_id
                    ))

                measurement_type = definition["measurement_type"]

            numeric_value = None
            rating_value = None

            if measurement_type == "numeric":
                try:
                    numeric_value = float(value)
                except (TypeError, ValueError):
                    flash("Please enter a valid numerical measurement.")
                    return redirect(url_for(
                        "main.edit_observation",
                        observation_id=observation_id
                    ))

                if not math.isfinite(numeric_value):
                    flash("Please enter a finite numerical measurement.")
                    return redirect(url_for(
                        "main.edit_observation",
                        observation_id=observation_id
                    ))

            elif measurement_type == "rating":
                try:
                    rating_value = int(value)
                except (TypeError, ValueError):
                    flash("Please select a valid rating.")
                    return redirect(url_for(
                        "main.edit_observation",
                        observation_id=observation_id
                    ))

                if rating_value not in range(1, 6):
                    flash("Ratings must be between 1 and 5.")
                    return redirect(url_for(
                        "main.edit_observation",
                        observation_id=observation_id
                    ))

            else:
                flash("Invalid measurement type.")
                return redirect(url_for(
                    "main.edit_observation",
                    observation_id=observation_id
                ))

            validated_measurements.append({
                "existing_id": measurement_id if existing_measurement else None,
                "version_id": (
                    existing_measurement["definition_version_id"]
                    if existing_measurement else definition["version_id"]
                ),
                "name": (
                    existing_measurement["measurement_name"]
                    if existing_measurement else definition["name"]
                ),
                "type": measurement_type,
                "unit": (
                    existing_measurement["unit"]
                    if existing_measurement else definition["unit"]
                ),
                "rating_labels": (
                    existing_measurement["rating_labels"]
                    if existing_measurement else definition["rating_labels"]
                ),
                "numeric_value": numeric_value,
                "rating_value": rating_value,
                "label": label or None
            })

        db.execute("""
            UPDATE wellness_observations
            SET observation_date = ?,
                category = ?,
                subcategory = ?,
                title = ?,
                description = ?,
                is_important = ?
            WHERE id = ?
        """, (
            observation_date,
            category,
            subcategory,
            title,
            description,
            is_important,
            observation_id
        ))

        if title:
            db.execute("""
                INSERT OR IGNORE INTO saved_titles
                (user_id, title, record_type, category)
                VALUES (?, ?, 'observation', ?)
            """, (session["user_id"], title, category))

        if submitted_existing_ids:
            placeholders = ",".join("?" for _ in submitted_existing_ids)

            db.execute(f"""
                DELETE FROM observation_measurements
                WHERE observation_id = ?
                AND id NOT IN ({placeholders})
            """, (observation_id, *submitted_existing_ids))
        else:
            db.execute("""
                DELETE FROM observation_measurements
                WHERE observation_id = ?
            """, (observation_id,))

        for measurement in validated_measurements:
            if measurement["existing_id"]:
                db.execute("""
                    UPDATE observation_measurements
                    SET numeric_value = ?,
                        rating_value = ?,
                        measurement_label = ?
                    WHERE id = ? AND observation_id = ?
                """, (
                    measurement["numeric_value"],
                    measurement["rating_value"],
                    measurement["label"],
                    measurement["existing_id"],
                    observation_id
                ))
            else:
                db.execute("""
                    INSERT INTO observation_measurements (
                        observation_id,
                        definition_version_id,
                        measurement_name,
                        measurement_type,
                        numeric_value,
                        unit,
                        rating_value,
                        rating_labels,
                        measurement_label
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    observation_id,
                    measurement["version_id"],
                    measurement["name"],
                    measurement["type"],
                    measurement["numeric_value"],
                    measurement["unit"],
                    measurement["rating_value"],
                    measurement["rating_labels"],
                    measurement["label"]
                ))

        db.commit()

        flash("Wellness observation updated successfully!")
        return redirect(url_for("main.view_observations"))

    existing_measurements = db.execute("""
        SELECT *
        FROM observation_measurements
        WHERE observation_id = ?
        ORDER BY id
    """, (observation_id,)).fetchall()

    measurement_definitions = db.execute("""
        SELECT
            d.id,
            d.name,
            v.id AS version_id,
            v.measurement_type,
            v.unit,
            v.rating_labels
        FROM measurement_definitions d
        JOIN measurement_definition_versions v
            ON d.id = v.definition_id
        WHERE d.user_id = ?
            AND d.is_active = 1
            AND v.is_current = 1
        ORDER BY d.name
    """, (session["user_id"],)).fetchall()

    return render_template(
        "edit_observation.html",
        observation=observation,
        pet_categories=pet_categories,
        subcategory_options=subcategory_options,
        existing_measurements=[
            dict(measurement) for measurement in existing_measurements
        ],
        measurement_definitions=[
            dict(definition) for definition in measurement_definitions
        ]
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

        return redirect(url_for("main.home"))

    return render_template("login.html")


@main.route("/logout", methods=["POST"])
def logout():
    session.clear()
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

    end_date = date.today() + timedelta(days=365)

    recurring_series = db.execute(
        """
        SELECT
            reminder_series.id,
            reminder_series.recurrence,
            reminder_series.anchor_day,
            reminder_series.title,
            reminder_series.description,
            reminder_series.category
        FROM reminder_series
        JOIN pets
            ON reminder_series.pet_id = pets.id
        WHERE pets.user_id = ?
            AND reminder_series.is_active = 1
            AND reminder_series.recurrence != 'none'
        """,
        (session["user_id"],)
    ).fetchall()

    for series in recurring_series:
        generate_future_reminders(db, series, end_date)

    db.commit()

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

    activities = db.execute(
        """
        SELECT
            care_activities.id,
            care_activities.pet_id,
            care_activities.title,
            care_activities.activity_type AS event_type,
            care_activities.subcategory,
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
            wellness_observations.subcategory,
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

    reminders = db.execute(
        """
        SELECT
            reminder_occurrences.id,
            reminder_series.pet_id,
            reminder_occurrences.title,
            reminder_occurrences.description,
            reminder_occurrences.category AS event_type,
            reminder_occurrences.due_date AS event_date,
            reminder_occurrences.due_time AS event_time,
            reminder_occurrences.status,
            reminder_series.id AS series_id,
            reminder_series.recurrence,
            reminder_series.anchor_day,
            pets.name AS pet_name,
            'reminder' AS event_category
        FROM reminder_occurrences
        JOIN reminder_series
            ON reminder_occurrences.series_id = reminder_series.id
        JOIN pets
            ON reminder_series.pet_id = pets.id
        WHERE pets.user_id = ?
        """,
        (session["user_id"],)
    ).fetchall()

    events.extend(dict(event) for event in observations)
    events.extend(dict(event) for event in reminders)

    return render_template(
        "calendar.html",
        pets=pets,
        events=events,
        pet_categories=pet_categories
    )


@main.route("/reminders/add", methods=["POST"])
@login_required
def add_reminder():
    db = get_db()

    pet_id = request.form.get("pet_id", "").strip()
    title = request.form.get("title", "").strip()
    description = request.form.get("description", "").strip()
    category = request.form.get("category", "").strip() or None
    due_date = request.form.get("due_date", "").strip()
    due_time = request.form.get("due_time", "").strip()
    recurrence = request.form.get("recurrence", "none").strip()

    if not all([pet_id, title, due_date, due_time]):
        flash("Please complete all required reminder fields.")
        return redirect(url_for("main.calendar"))

    try:
        pet_id = int(pet_id)
    except ValueError:
        flash("Please select a valid pet.")
        return redirect(url_for("main.calendar"))

    pet = db.execute(
        "SELECT id FROM pets WHERE id = ? AND user_id = ?",
        (pet_id, session["user_id"])
    ).fetchone()

    if pet is None:
        flash("Please select one of your pets.")
        return redirect(url_for("main.calendar"))

    if category:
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
            return redirect(url_for("main.calendar"))

    try:
        parsed_date = datetime.strptime(due_date, "%Y-%m-%d")
        parsed_time = datetime.strptime(due_time, "%H:%M")

        if parsed_date.strftime("%Y-%m-%d") != due_date:
            raise ValueError

        if parsed_time.strftime("%H:%M") != due_time:
            raise ValueError

    except ValueError:
        flash("Please enter a valid reminder date and time.")
        return redirect(url_for("main.calendar"))

    allowed_recurrences = ["none", "daily", "weekly", "monthly"]

    if recurrence not in allowed_recurrences:
        flash("Please select a valid recurrence option.")
        return redirect(url_for("main.calendar"))

    anchor_day = (
        parsed_date.day if recurrence == "monthly" else None
    )

    cursor = db.execute(
        """
        INSERT INTO reminder_series (
            pet_id,
            title,
            description,
            category,
            recurrence,
            anchor_day
        )
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        (
            pet_id,
            title,
            description or None,
            category,
            recurrence,
            anchor_day
        )
    )

    series_id = cursor.lastrowid

    db.execute(
        """
        INSERT INTO reminder_occurrences (
            series_id,
            title,
            description,
            category,
            due_date,
            due_time
        )
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        (
            series_id,
            title,
            description or None,
            category,
            due_date,
            due_time
        )
    )

    db.commit()

    flash("Reminder created successfully!", "success")
    return redirect(url_for("main.calendar"))

def get_next_reminder_date(current_due_date, recurrence, anchor_day=None):
    if recurrence == "daily":
        return current_due_date + timedelta(days=1)

    if recurrence == "weekly":
        return current_due_date + timedelta(weeks=1)

    if recurrence == "monthly":
        next_month = current_due_date.month + 1
        next_year = current_due_date.year

        if next_month > 12:
            next_month = 1
            next_year += 1

        original_day = anchor_day or current_due_date.day
        last_day = monthrange(next_year, next_month)[1]
        next_day = min(original_day, last_day)

        return date(next_year, next_month, next_day)

    return None

def generate_future_reminders(db, series, end_date):
    latest = db.execute(
        """
        SELECT due_date, due_time
        FROM reminder_occurrences
        WHERE series_id = ?
        ORDER BY due_date DESC, due_time DESC, id DESC
        LIMIT 1
        """,
        (series["id"],)
    ).fetchone()

    if latest is None:
        return

    current_date = date.fromisoformat(latest["due_date"])

    while True:
        next_date = get_next_reminder_date(
            current_date,
            series["recurrence"],
            series["anchor_day"]
        )

        if next_date is None or next_date > end_date:
            break

        next_date_string = next_date.isoformat()

        existing = db.execute(
            """
            SELECT id
            FROM reminder_occurrences
            WHERE series_id = ? AND due_date = ?
            """,
            (series["id"], next_date_string)
        ).fetchone()

        deleted = db.execute(
            """
            SELECT id
            FROM reminder_exceptions
            WHERE series_id = ? AND due_date = ?
            """,
            (series["id"], next_date_string)
        ).fetchone()

        if existing is None and deleted is None:
            db.execute(
                """
                INSERT INTO reminder_occurrences (
                    series_id,
                    title,
                    description,
                    category,
                    due_date,
                    due_time
                )
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    series["id"],
                    series["title"],
                    series["description"],
                    series["category"],
                    next_date_string,
                    latest["due_time"]
                )
            )

        current_date = next_date

@main.route("/reminders/<int:occurrence_id>/edit", methods=["POST"])
@login_required
def edit_reminder(occurrence_id):
    db = get_db()

    reminder = db.execute(
        """
        SELECT
            ro.id,
            ro.series_id,
            ro.title,
            ro.description,
            ro.category,
            ro.due_date,
            ro.due_time,
            ro.status,
            rs.pet_id,
            rs.recurrence,
            rs.anchor_day
        FROM reminder_occurrences AS ro
        JOIN reminder_series AS rs
            ON ro.series_id = rs.id
        JOIN pets
            ON rs.pet_id = pets.id
        WHERE ro.id = ?
            AND pets.user_id = ?
        """,
        (occurrence_id, session["user_id"])
    ).fetchone()

    if reminder is None:
        flash("Reminder not found.")
        return redirect(url_for("main.calendar"))

    if reminder["status"] != "scheduled":
        flash("Only scheduled reminders can be edited.")
        return redirect(url_for("main.calendar"))

    title = request.form.get("title", "").strip()
    description = request.form.get("description", "").strip()
    category = request.form.get("category", "").strip() or None
    due_date = request.form.get("due_date", "").strip()
    due_time = request.form.get("due_time", "").strip()
    edit_scope = request.form.get("edit_scope_choice", "this")

    if not all([title, due_date, due_time]):
        flash("Please complete all required reminder fields.")
        return redirect(url_for("main.calendar"))

    if edit_scope not in ["this", "following"]:
        flash("Please select a valid editing option.")
        return redirect(url_for("main.calendar"))

    if category:
        categories = db.execute(
            """
            SELECT category_name
            FROM pet_tracking_categories
            WHERE pet_id = ?
            """,
            (reminder["pet_id"],)
        ).fetchall()

        valid_categories = [
            item["category_name"] for item in categories
        ]

        if category not in valid_categories:
            flash("Please select a valid tracking category for this pet.")
            return redirect(url_for("main.calendar"))

    try:
        parsed_date = datetime.strptime(due_date, "%Y-%m-%d")
        parsed_time = datetime.strptime(due_time, "%H:%M")

        if parsed_date.strftime("%Y-%m-%d") != due_date:
            raise ValueError

        if parsed_time.strftime("%H:%M") != due_time:
            raise ValueError

    except ValueError:
        flash("Please enter a valid reminder date and time.")
        return redirect(url_for("main.calendar"))

    new_date = parsed_date.date()
    original_date = date.fromisoformat(reminder["due_date"])

    new_anchor_day = (
        new_date.day
        if new_date != original_date
        else reminder["anchor_day"]
    )

    if reminder["recurrence"] == "none":
        edit_scope = "this"

    if edit_scope == "this":
        db.execute(
            """
            UPDATE reminder_occurrences
            SET title = ?,
                description = ?,
                category = ?,
                due_date = ?,
                due_time = ?
            WHERE id = ?
                AND status = 'scheduled'
            """,
            (
                title,
                description or None,
                category,
                due_date,
                due_time,
                occurrence_id
            )
        )

    else:
        if reminder["recurrence"] == "monthly":
            db.execute(
                """
                UPDATE reminder_series
                SET title = ?,
                    description = ?,
                    category = ?,
                    anchor_day = ?
                WHERE id = ?
                """,
                (
                    title,
                    description or None,
                    category,
                    new_anchor_day,
                    reminder["series_id"]
                )
            )
        else:
            db.execute(
                """
                UPDATE reminder_series
                SET title = ?,
                    description = ?,
                    category = ?
                WHERE id = ?
                """,
                (
                    title,
                    description or None,
                    category,
                    reminder["series_id"]
                )
            )

        future_reminders = db.execute(
            """
            SELECT id, due_date
            FROM reminder_occurrences
            WHERE series_id = ?
                AND status = 'scheduled'
                AND due_date >= ?
            ORDER BY due_date
            """,
            (
                reminder["series_id"],
                reminder["due_date"]
            )
        ).fetchall()

        date_difference = (new_date - original_date).days

        for future in future_reminders:
            current_date = date.fromisoformat(future["due_date"])

            if reminder["recurrence"] == "monthly":
                month_difference = (
                    (current_date.year - original_date.year) * 12
                    + current_date.month
                    - original_date.month
                )

                adjusted_date = new_date

                for _ in range(month_difference):
                    adjusted_date = get_next_reminder_date(
                        adjusted_date,
                        "monthly",
                        new_anchor_day
                    )

            else:
                adjusted_date = current_date + timedelta(
                    days=date_difference
                )

            db.execute(
                """
                UPDATE reminder_occurrences
                SET title = ?,
                    description = ?,
                    category = ?,
                    due_date = ?,
                    due_time = ?
                WHERE id = ?
                    AND status = 'scheduled'
                """,
                (
                    title,
                    description or None,
                    category,
                    adjusted_date.isoformat(),
                    due_time,
                    future["id"]
                )
            )

    db.commit()

    flash("Reminder updated successfully!", "success")
    return redirect(url_for("main.calendar"))

@main.route("/reminders/<int:occurrence_id>/complete", methods=["POST"])
@login_required
def complete_reminder(occurrence_id):
    db = get_db()

    reminder = db.execute(
        """
        SELECT
            ro.id,
            ro.title,
            ro.description,
            ro.category,
            ro.due_date,
            ro.due_time,
            ro.status,
            rs.id AS series_id,
            rs.recurrence,
            rs.anchor_day,
            rs.is_active
        FROM reminder_occurrences AS ro
        JOIN reminder_series AS rs
            ON ro.series_id = rs.id
        JOIN pets
            ON rs.pet_id = pets.id
        WHERE ro.id = ?
            AND pets.user_id = ?
        """,
        (occurrence_id, session["user_id"])
    ).fetchone()

    if reminder is None:
        flash("Reminder not found.")
        return redirect(url_for("main.calendar"))

    if reminder["status"] == "completed":
        flash("This reminder has already been completed.")
        return redirect(url_for("main.calendar"))

    # Mark the selected occurrence as completed.
    completed_at = datetime.now().isoformat(timespec="seconds")

    db.execute(
        """
        UPDATE reminder_occurrences
        SET status = 'completed',
            completed_at = ?
        WHERE id = ?
            AND status = 'scheduled'
        """,
        (completed_at, occurrence_id)
    )

    db.commit()

    return redirect(url_for("main.calendar"))

@main.route("/reminders/<int:occurrence_id>/delete", methods=["POST"])
@login_required
def delete_reminder(occurrence_id):
    db = get_db()

    reminder = db.execute(
        """
        SELECT
            ro.id,
            ro.series_id,
            ro.due_date,
            ro.status,
            rs.recurrence
        FROM reminder_occurrences AS ro
        JOIN reminder_series AS rs
            ON ro.series_id = rs.id
        JOIN pets
            ON rs.pet_id = pets.id
        WHERE ro.id = ?
            AND pets.user_id = ?
        """,
        (occurrence_id, session["user_id"])
    ).fetchone()

    if reminder is None:
        flash("Reminder not found.")
        return redirect(url_for("main.calendar"))

    if reminder["status"] != "scheduled":
        flash("Only scheduled reminders can be deleted.")
        return redirect(url_for("main.calendar"))

    delete_scope = request.form.get("delete_scope", "this")

    if delete_scope not in ["this", "following"]:
        flash("Please select a valid deletion option.")
        return redirect(url_for("main.calendar"))

    if reminder["recurrence"] == "none":
        delete_scope = "this"

    if delete_scope == "this":
        if reminder["recurrence"] != "none":
            db.execute(
                """
                INSERT OR IGNORE INTO reminder_exceptions (
                    series_id,
                    due_date
                )
                VALUES (?, ?)
                """,
                (reminder["series_id"], reminder["due_date"])
            )

        db.execute(
            """
            DELETE FROM reminder_occurrences
            WHERE id = ?
            """,
            (occurrence_id,)
        )

        flash("Reminder deleted successfully!", "success")

    else:
        db.execute(
            """
            DELETE FROM reminder_occurrences
            WHERE series_id = ?
                AND status = 'scheduled'
                AND due_date > ?
            """,
            (reminder["series_id"], reminder["due_date"])
        )

        db.execute(
            """
            UPDATE reminder_series
            SET is_active = 0
            WHERE id = ?
            """,
            (reminder["series_id"],)
        )

        flash("Future scheduled occurrences were deleted.", "success")

    db.commit()

    return redirect(url_for("main.calendar"))

@main.route("/reminders/<int:occurrence_id>/dismiss", methods=["POST"])
@login_required
def dismiss_reminder(occurrence_id):
    db = get_db()
    user_id = session["user_id"]

    reminder = db.execute("""
        SELECT
            reminder_occurrences.id,
            reminder_occurrences.due_date,
            reminder_occurrences.status
        FROM reminder_occurrences
        JOIN reminder_series
            ON reminder_occurrences.series_id = reminder_series.id
        JOIN pets
            ON reminder_series.pet_id = pets.id
        WHERE reminder_occurrences.id = ?
            AND pets.user_id = ?
    """, (occurrence_id, user_id)).fetchone()

    if not reminder:
        flash("Reminder not found.", "danger")
        return redirect(url_for("main.analytics"))

    if reminder["status"] != "scheduled":
        flash("Only scheduled reminders can be dismissed.", "warning")
        return redirect(url_for("main.analytics"))

    if reminder["due_date"] >= date.today().isoformat():
        flash("Only overdue reminders can be dismissed.", "warning")
        return redirect(url_for("main.analytics"))

    db.execute("""
        UPDATE reminder_occurrences
        SET dismissed_at = CURRENT_TIMESTAMP
        WHERE id = ?
            AND dismissed_at IS NULL
    """, (occurrence_id,))

    db.commit()

    flash("Overdue reminder dismissed from Analytics.", "success")

    selected_pet_ids = request.form.getlist("pet_ids", type=int)
    date_range = request.form.get("date_range", "all_time")

    return redirect(url_for(
        "main.analytics",
        pet_ids=selected_pet_ids,
        date_range=date_range,
        filter_applied=1
    ))

@main.route("/analytics")
@login_required
def analytics():
    db = get_db()
    user_id = session["user_id"]
    today = date.today()
    today_string = today.isoformat()
    reminder_end_date = today + timedelta(days=7)

    pets = db.execute("""
        SELECT id, name
        FROM pets
        WHERE user_id = ?
        ORDER BY name
    """, (user_id,)).fetchall()

    available_pet_ids = {pet["id"] for pet in pets}

    selected_pet_ids = request.args.getlist("pet_ids", type=int)
    selected_pet_ids = [
        pet_id for pet_id in selected_pet_ids
        if pet_id in available_pet_ids
    ]

    if "filter_applied" not in request.args:
        selected_pet_ids = list(available_pet_ids)

    # Shared date filter
    date_range = request.args.get("date_range", "all_time")

    valid_date_ranges = {
        "last_7_days",
        "last_30_days",
        "last_90_days",
        "last_6_months",
        "last_year",
        "all_time"
    }

    if date_range not in valid_date_ranges:
        date_range = "all_time"

    start_date = None
    end_date = today_string

    if date_range in ("last_7_days", "last_30_days", "last_90_days"):
        days = {
            "last_7_days": 7,
            "last_30_days": 30,
            "last_90_days": 90
        }[date_range]

        start_date = (today - timedelta(days=days - 1)).isoformat()

    elif date_range in ("last_6_months", "last_year"):
        months = 6 if date_range == "last_6_months" else 12

        month_index = today.year * 12 + today.month - 1 - months
        start_year = month_index // 12
        start_month = month_index % 12 + 1

        last_day = calendar.monthrange(start_year, start_month)[1]
        start_day = min(today.day, last_day)

        start_date = date(
            start_year,
            start_month,
            start_day
        ).isoformat()

    activity_breakdown = []
    observation_breakdown = []
    activity_trends = []
    observation_trends = []
    measurement_history = []

    upcoming_reminders = []
    overdue_reminders = []
    care_goals = []

    trend_interval = "month"

    if selected_pet_ids:
        placeholders = ",".join("?" for _ in selected_pet_ids)

        # Generate recurring reminders through the next seven days.
        recurring_series = db.execute(f"""
            SELECT
                reminder_series.id,
                reminder_series.recurrence,
                reminder_series.anchor_day,
                reminder_series.title,
                reminder_series.description,
                reminder_series.category
            FROM reminder_series
            JOIN pets
                ON reminder_series.pet_id = pets.id
            WHERE pets.user_id = ?
                AND reminder_series.pet_id IN ({placeholders})
                AND reminder_series.is_active = 1
                AND reminder_series.recurrence != 'none'
        """, [user_id] + selected_pet_ids).fetchall()

        for series in recurring_series:
            generate_future_reminders(
                db,
                series,
                reminder_end_date
            )

        db.commit()

        # Determine whether All Time should use monthly or quarterly trends.
        if date_range == "all_time":
            date_bounds = db.execute(f"""
                SELECT MIN(record_date) AS first_date,
                       MAX(record_date) AS last_date
                FROM (
                    SELECT activity_date AS record_date
                    FROM care_activities
                    JOIN pets ON care_activities.pet_id = pets.id
                    WHERE pets.user_id = ?
                    AND care_activities.pet_id IN ({placeholders})

                    UNION ALL

                    SELECT observation_date AS record_date
                    FROM wellness_observations
                    JOIN pets ON wellness_observations.pet_id = pets.id
                    WHERE pets.user_id = ?
                    AND wellness_observations.pet_id IN ({placeholders})
                )
            """, [user_id] + selected_pet_ids +
                 [user_id] + selected_pet_ids).fetchone()

            if date_bounds["first_date"] and date_bounds["last_date"]:
                first_date = date.fromisoformat(date_bounds["first_date"])
                last_date = date.fromisoformat(date_bounds["last_date"])

                if (last_date - first_date).days > 730:
                    trend_interval = "quarter"

        elif date_range == "last_7_days":
            trend_interval = "day"

        elif date_range in ("last_30_days", "last_90_days"):
            trend_interval = "week"

        else:
            trend_interval = "month"

        # Build the trend grouping expressions.
        if trend_interval == "day":
            activity_period = "strftime('%Y-%m-%d', activity_date)"
            observation_period = "strftime('%Y-%m-%d', observation_date)"

        elif trend_interval == "week":
            activity_period = "strftime('%Y-%W', activity_date)"
            observation_period = "strftime('%Y-%W', observation_date)"

        elif trend_interval == "quarter":
            activity_period = """
                strftime('%Y', activity_date) || '-Q' ||
                CAST(((CAST(strftime('%m', activity_date) AS INTEGER) - 1) / 3) + 1 AS INTEGER)
            """
            observation_period = """
                strftime('%Y', observation_date) || '-Q' ||
                CAST(((CAST(strftime('%m', observation_date) AS INTEGER) - 1) / 3) + 1 AS INTEGER)
            """

        else:
            activity_period = "strftime('%Y-%m', activity_date)"
            observation_period = "strftime('%Y-%m', observation_date)"

        # Shared date conditions
        activity_date_condition = ""
        observation_date_condition = ""
        activity_date_params = []
        observation_date_params = []

        if start_date:
            activity_date_condition += " AND activity_date >= ?"
            observation_date_condition += " AND observation_date >= ?"
            activity_date_params.append(start_date)
            observation_date_params.append(start_date)

        activity_date_condition += " AND activity_date <= ?"
        observation_date_condition += " AND observation_date <= ?"
        activity_date_params.append(end_date)
        observation_date_params.append(end_date)

        # Activity breakdown grouped by category and subcategory.
        activity_breakdown_rows = db.execute(f"""
            SELECT
                activity_type,
                COALESCE(
                    NULLIF(TRIM(subcategory), ''),
                    'Uncategorized'
                ) AS subcategory,
                COUNT(*) AS total
            FROM care_activities
            JOIN pets ON care_activities.pet_id = pets.id
            WHERE pets.user_id = ?
            AND care_activities.pet_id IN ({placeholders})
            {activity_date_condition}
            GROUP BY activity_type, subcategory
            ORDER BY activity_type, total DESC
        """, [user_id] + selected_pet_ids +
             activity_date_params).fetchall()

        category_groups = {}

        for row in activity_breakdown_rows:
            category = row["activity_type"]

            if category not in category_groups:
                category_groups[category] = {
                    "category": category,
                    "total": 0,
                    "subcategories": []
                }

            category_groups[category]["total"] += row["total"]

            category_groups[category]["subcategories"].append({
                "subcategory": row["subcategory"],
                "total": row["total"]
            })

        activity_breakdown = sorted(
            category_groups.values(),
            key=lambda item: item["total"],
            reverse=True
        )

        observation_breakdown_rows = db.execute(f"""
            SELECT
                category,
                COALESCE(
                    NULLIF(TRIM(subcategory), ''),
                    'Uncategorized'
                ) AS subcategory,
                COUNT(*) AS total
            FROM wellness_observations
            JOIN pets ON wellness_observations.pet_id = pets.id
            WHERE pets.user_id = ?
            AND wellness_observations.pet_id IN ({placeholders})
            {observation_date_condition}
            GROUP BY category, subcategory
            ORDER BY category, total DESC
        """, [user_id] + selected_pet_ids +
             observation_date_params).fetchall()

        observation_category_groups = {}

        for row in observation_breakdown_rows:
            category = row["category"]

            if category not in observation_category_groups:
                observation_category_groups[category] = {
                    "category": category,
                    "total": 0,
                    "subcategories": []
                }

            observation_category_groups[category]["total"] += row["total"]

            observation_category_groups[category]["subcategories"].append({
                "subcategory": row["subcategory"],
                "total": row["total"]
            })

        observation_breakdown = sorted(
            observation_category_groups.values(),
            key=lambda item: item["total"],
            reverse=True
        )

        activity_trends = db.execute(f"""
            SELECT
                {activity_period} AS month,
                COUNT(*) AS total
            FROM care_activities
            JOIN pets ON care_activities.pet_id = pets.id
            WHERE pets.user_id = ?
            AND care_activities.pet_id IN ({placeholders})
            {activity_date_condition}
            GROUP BY month
            ORDER BY month
        """, [user_id] + selected_pet_ids +
             activity_date_params).fetchall()

        observation_trends = db.execute(f"""
            SELECT
                {observation_period} AS month,
                COUNT(*) AS total
            FROM wellness_observations
            JOIN pets ON wellness_observations.pet_id = pets.id
            WHERE pets.user_id = ?
            AND wellness_observations.pet_id IN ({placeholders})
            {observation_date_condition}
            GROUP BY month
            ORDER BY month
        """, [user_id] + selected_pet_ids +
             observation_date_params).fetchall()

        measurement_history = db.execute(f"""
            SELECT
                pets.id AS pet_id,
                pets.name AS pet_name,
                care_activities.activity_date AS record_date,
                'Activity' AS record_type,
                measurement_definitions.id AS definition_id,
                activity_measurements.definition_version_id,
                activity_measurements.measurement_name,
                activity_measurements.measurement_type,
                activity_measurements.rating_labels,
                activity_measurements.numeric_value,
                activity_measurements.rating_value,
                activity_measurements.unit,
                activity_measurements.measurement_label
            FROM activity_measurements
            JOIN care_activities
                ON activity_measurements.activity_id = care_activities.id
            JOIN pets
                ON care_activities.pet_id = pets.id
            JOIN measurement_definition_versions
                ON activity_measurements.definition_version_id =
                   measurement_definition_versions.id
            JOIN measurement_definitions
                ON measurement_definition_versions.definition_id =
                   measurement_definitions.id
            WHERE pets.user_id = ?
            AND care_activities.pet_id IN ({placeholders})
            {"AND care_activities.activity_date >= ?" if start_date else ""}
            AND care_activities.activity_date <= ?

            UNION ALL

            SELECT
                pets.id AS pet_id,
                pets.name AS pet_name,
                wellness_observations.observation_date AS record_date,
                'Observation' AS record_type,
                measurement_definitions.id AS definition_id,
                observation_measurements.definition_version_id,
                observation_measurements.measurement_name,
                observation_measurements.measurement_type,
                observation_measurements.rating_labels,
                observation_measurements.numeric_value,
                observation_measurements.rating_value,
                observation_measurements.unit,
                observation_measurements.measurement_label
            FROM observation_measurements
            JOIN wellness_observations
                ON observation_measurements.observation_id =
                   wellness_observations.id
            JOIN pets
                ON wellness_observations.pet_id = pets.id
            JOIN measurement_definition_versions
                ON observation_measurements.definition_version_id =
                   measurement_definition_versions.id
            JOIN measurement_definitions
                ON measurement_definition_versions.definition_id =
                   measurement_definitions.id
            WHERE pets.user_id = ?
            AND wellness_observations.pet_id IN ({placeholders})
            {"AND wellness_observations.observation_date >= ?" if start_date else ""}
            AND wellness_observations.observation_date <= ?

            ORDER BY record_date
        """,
        [user_id] + selected_pet_ids +
        ([start_date] if start_date else []) + [end_date] +
        [user_id] + selected_pet_ids +
        ([start_date] if start_date else []) + [end_date]
        ).fetchall()

        # Upcoming reminders: today through seven days from today.
        upcoming_reminders = db.execute(f"""
            SELECT
                reminder_occurrences.id,
                reminder_series.pet_id,
                reminder_occurrences.title,
                reminder_occurrences.description,
                reminder_occurrences.category,
                reminder_occurrences.due_date,
                reminder_occurrences.due_time,
                reminder_series.recurrence,
                pets.name AS pet_name
            FROM reminder_occurrences
            JOIN reminder_series
                ON reminder_occurrences.series_id = reminder_series.id
            JOIN pets
                ON reminder_series.pet_id = pets.id
            WHERE pets.user_id = ?
                AND reminder_series.pet_id IN ({placeholders})
                AND reminder_occurrences.status = 'scheduled'
                AND reminder_occurrences.dismissed_at IS NULL
                AND reminder_occurrences.due_date BETWEEN ? AND ?
            ORDER BY reminder_occurrences.due_date,
                     reminder_occurrences.due_time
        """, [user_id] + selected_pet_ids +
             [today_string, reminder_end_date.isoformat()]).fetchall()

        # Overdue reminders: before today, not completed or dismissed.
        overdue_reminders = db.execute(f"""
            SELECT
                reminder_occurrences.id,
                reminder_series.pet_id,
                reminder_occurrences.title,
                reminder_occurrences.description,
                reminder_occurrences.category,
                reminder_occurrences.due_date,
                reminder_occurrences.due_time,
                reminder_series.recurrence,
                pets.name AS pet_name
            FROM reminder_occurrences
            JOIN reminder_series
                ON reminder_occurrences.series_id = reminder_series.id
            JOIN pets
                ON reminder_series.pet_id = pets.id
            WHERE pets.user_id = ?
                AND reminder_series.pet_id IN ({placeholders})
                AND reminder_occurrences.status = 'scheduled'
                AND reminder_occurrences.dismissed_at IS NULL
                AND reminder_occurrences.due_date < ?
            ORDER BY reminder_occurrences.due_date,
                     reminder_occurrences.due_time
        """, [user_id] + selected_pet_ids + [today_string]).fetchall()

        care_goal_rows = db.execute(f"""
            SELECT
                care_goals.*,
                pets.name AS pet_name
            FROM care_goals
            JOIN pets
                ON care_goals.pet_id = pets.id
            WHERE pets.user_id = ?
                AND care_goals.pet_id IN ({placeholders})
                AND care_goals.is_active = 1
            ORDER BY pets.name, care_goals.created_at DESC
        """, [user_id] + selected_pet_ids).fetchall()

        for goal in care_goal_rows:
            goal = dict(goal)

            # Determine the current weekly or monthly period.
            if goal["frequency"] == "weekly":
                period_start = today - timedelta(days=today.weekday())
            else:
                period_start = today.replace(day=1)

            effective_start = max(
                period_start,
                date.fromisoformat(goal["start_date"])
            )

            effective_end = today

            if goal["end_date"]:
                goal_end = date.fromisoformat(goal["end_date"])
                effective_end = min(effective_end, goal_end)

            progress = 0

            if effective_start <= effective_end:
                if goal["record_type"] == "activity":
                    table_name = "care_activities"
                    date_column = "activity_date"
                    category_column = "activity_type"
                else:
                    table_name = "wellness_observations"
                    date_column = "observation_date"
                    category_column = "category"

                count_sql = f"""
                    SELECT COUNT(*) AS total
                    FROM {table_name}
                    WHERE pet_id = ?
                        AND {category_column} = ?
                        AND {date_column} BETWEEN ? AND ?
                """

                count_params = [
                    goal["pet_id"],
                    goal["category"],
                    effective_start.isoformat(),
                    effective_end.isoformat()
                ]

                if goal["subcategory"]:
                    count_sql += " AND subcategory = ?"
                    count_params.append(goal["subcategory"])

                progress_row = db.execute(
                    count_sql,
                    count_params
                ).fetchone()

                progress = progress_row["total"]

            target = goal["target_count"]

            goal["progress"] = progress
            goal["target"] = target
            goal["remaining"] = max(target - progress, 0)
            goal["progress_percent"] = min(
                round((progress / target) * 100),
                100
            )
            goal["period_start"] = period_start.isoformat()
            goal["period_end"] = today.isoformat()

            care_goals.append(goal)

    activity_breakdown = list(activity_breakdown)
    observation_breakdown = [dict(row) for row in observation_breakdown]
    activity_trends = [dict(row) for row in activity_trends]
    observation_trends = [dict(row) for row in observation_trends]
    measurement_history = [dict(row) for row in measurement_history]
    upcoming_reminders = [dict(row) for row in upcoming_reminders]
    overdue_reminders = [dict(row) for row in overdue_reminders]

    total_activities = sum(row["total"] for row in activity_breakdown)
    total_observations = sum(row["total"] for row in observation_breakdown)
    total_pets = len(selected_pet_ids)

    return render_template(
        "analytics.html",
        pets=pets,
        selected_pet_ids=selected_pet_ids,
        date_range=date_range,
        start_date=start_date,
        end_date=end_date,
        trend_interval=trend_interval,
        activity_breakdown=activity_breakdown,
        observation_breakdown=observation_breakdown,
        activity_trends=activity_trends,
        observation_trends=observation_trends,
        measurement_history=measurement_history,
        upcoming_reminders=upcoming_reminders,
        overdue_reminders=overdue_reminders,
        care_goals=care_goals,
        total_activities=total_activities,
        total_observations=total_observations,
        total_pets=total_pets
    )