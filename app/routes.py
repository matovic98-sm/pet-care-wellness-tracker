from flask import Blueprint, render_template, request, redirect, url_for, flash
from app.db import get_db

main = Blueprint("main", __name__)

@main.route("/")
def home():
    db = get_db()
    pets = db.execute(
        "SELECT * FROM pets ORDER BY name"
    ).fetchall()

    return render_template("index.html", pets=pets)

@main.route("/pets/add", methods=["POST"])
def add_pet():
    name = request.form.get("name", "").strip()
    animal_type = request.form.get("animal_type", "").strip()
    breed = request.form.get("breed", "").strip()
    age = request.form.get("age") or None
    weight = request.form.get("weight") or None
    weight_unit = request.form.get("weight_unit", "lbs")

    if not name or not animal_type:
        flash("Pet name and animal type are required.")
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

    db = get_db()
    db.execute(
        """INSERT INTO pets
        (name, animal_type, breed, age, weight, weight_unit)
        VALUES (?, ?, ?, ?, ?, ?)""",
        (name, animal_type, breed, age, weight, weight_unit)
    )
    db.commit()

    flash(f"{name} was added successfully!")
    return redirect(url_for("main.home"))


@main.route("/pets/delete/<int:pet_id>", methods=["POST"])
def delete_pet(pet_id):
    db = get_db()

    db.execute(
        "DELETE FROM pets WHERE id = ?",
        (pet_id,)
    )
    db.commit()

    flash("Pet profile deleted successfully!")
    return redirect(url_for("main.home"))


@main.route("/pets/edit/<int:pet_id>", methods=["GET", "POST"])
def edit_pet(pet_id):
    db = get_db()

    pet = db.execute(
        "SELECT * FROM pets WHERE id = ?",
        (pet_id,)
    ).fetchone()

    if pet is None:
        flash("Pet profile not found.")
        return redirect(url_for("main.home"))

    if request.method == "POST":
        name = request.form.get("name", "").strip()
        animal_type = request.form.get("animal_type", "").strip()
        breed = request.form.get("breed", "").strip()
        age = request.form.get("age") or None
        weight = request.form.get("weight") or None
        weight_unit = request.form.get("weight_unit", "lbs")

        if not name or not animal_type:
            flash("Pet name and animal type are required.")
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

        db.execute(
            """UPDATE pets
            SET name = ?, animal_type = ?, breed = ?,
                age = ?, weight = ?, weight_unit = ?
            WHERE id = ?""",
            (name, animal_type, breed, age, weight, weight_unit, pet_id)
        )
        db.commit()

        flash(f"{name}'s profile was updated successfully!")
        return redirect(url_for("main.home"))

    return render_template("edit_pet.html", pet=pet)


@main.route("/activities/add", methods=["GET", "POST"])
def add_activity():
    db = get_db()

    pets = db.execute(
        "SELECT * FROM pets ORDER BY name"
    ).fetchall()

    if not pets:
        flash("Please add a pet profile before recording an activity.")
        return redirect(url_for("main.home"))

    if request.method == "POST":
        pet_id = request.form.get("pet_id")
        activity_type = request.form.get("activity_type", "").strip()
        activity_date = request.form.get("activity_date", "").strip()
        notes = request.form.get("notes", "").strip()

        pet = db.execute(
            "SELECT id FROM pets WHERE id = ?",
            (pet_id,)
        ).fetchone()

        if not pet:
            flash("Please select a valid pet.")
            return redirect(url_for("main.add_activity"))

        if activity_type not in ["Feeding", "Medication", "Grooming", "Exercise"]:
            flash("Please select a valid activity type.")
            return redirect(url_for("main.add_activity"))

        if not activity_date:
            flash("Please enter an activity date.")
            return redirect(url_for("main.add_activity"))

        db.execute(
            """INSERT INTO care_activities
            (pet_id, activity_type, activity_date, notes)
            VALUES (?, ?, ?, ?)""",
            (pet_id, activity_type, activity_date, notes)
        )
        db.commit()

        flash("Care activity recorded successfully!")
        return redirect(url_for("main.view_activities"))

    return render_template("add_activity.html", pets=pets)

@main.route("/activities")
def view_activities():
    db = get_db()

    activities = db.execute("""
        SELECT care_activities.*, pets.name AS pet_name
        FROM care_activities
        JOIN pets ON care_activities.pet_id = pets.id
        ORDER BY activity_date DESC, care_activities.id DESC
    """).fetchall()

    return render_template(
        "activities.html",
        activities=activities
    )


@main.route("/activities/edit/<int:activity_id>", methods=["GET", "POST"])
def edit_activity(activity_id):
    db = get_db()

    activity = db.execute("""
        SELECT care_activities.*, pets.name AS pet_name
        FROM care_activities
        JOIN pets ON care_activities.pet_id = pets.id
        WHERE care_activities.id = ?
    """, (activity_id,)).fetchone()

    if activity is None:
        flash("Care activity not found.")
        return redirect(url_for("main.view_activities"))

    if request.method == "POST":
        activity_type = request.form.get("activity_type", "").strip()
        activity_date = request.form.get("activity_date", "").strip()
        notes = request.form.get("notes", "").strip()

        if activity_type not in ["Feeding", "Medication", "Grooming", "Exercise"]:
            flash("Please select a valid activity type.")
            return redirect(url_for("main.edit_activity", activity_id=activity_id))

        if not activity_date:
            flash("Please enter an activity date.")
            return redirect(url_for("main.edit_activity", activity_id=activity_id))

        db.execute("""
            UPDATE care_activities
            SET activity_type = ?, activity_date = ?, notes = ?
            WHERE id = ?
        """, (activity_type, activity_date, notes, activity_id))

        db.commit()
        flash("Care activity updated successfully!")
        return redirect(url_for("main.view_activities"))

    return render_template("edit_activity.html", activity=activity)


@main.route("/activities/delete/<int:activity_id>", methods=["POST"])
def delete_activity(activity_id):
    db = get_db()

    activity = db.execute(
        "SELECT id FROM care_activities WHERE id = ?",
        (activity_id,)
    ).fetchone()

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
def add_observation():
    db = get_db()

    pets = db.execute(
        "SELECT * FROM pets ORDER BY name"
    ).fetchall()

    if not pets:
        flash("Please add a pet profile before recording an observation.")
        return redirect(url_for("main.home"))

    if request.method == "POST":
        pet_id = request.form.get("pet_id")
        observation_date = request.form.get("observation_date", "").strip()
        category = request.form.get("category", "").strip()
        description = request.form.get("description", "").strip()

        pet = db.execute(
            "SELECT id FROM pets WHERE id = ?",
            (pet_id,)
        ).fetchone()

        if not pet:
            flash("Please select a valid pet.")
            return redirect(url_for("main.add_observation"))

        if not observation_date or not category or not description:
            flash("Please complete all required fields.")
            return redirect(url_for("main.add_observation"))

        db.execute("""
            INSERT INTO wellness_observations
            (pet_id, observation_date, category, description)
            VALUES (?, ?, ?, ?)
        """, (pet_id, observation_date, category, description))

        db.commit()
        flash("Wellness observation recorded successfully!")
        return redirect(url_for("main.view_observations"))

    return render_template("add_observation.html", pets=pets)

@main.route("/observations")
def view_observations():
    db = get_db()

    observations = db.execute("""
        SELECT wellness_observations.*, pets.name AS pet_name
        FROM wellness_observations
        JOIN pets ON wellness_observations.pet_id = pets.id
        ORDER BY observation_date DESC, wellness_observations.id DESC
    """).fetchall()

    return render_template(
        "observations.html",
        observations=observations
    )
@main.route("/observations/edit/<int:observation_id>", methods=["GET", "POST"])
def edit_observation(observation_id):
    db = get_db()

    observation = db.execute("""
        SELECT wellness_observations.*, pets.name AS pet_name
        FROM wellness_observations
        JOIN pets ON wellness_observations.pet_id = pets.id
        WHERE wellness_observations.id = ?
    """, (observation_id,)).fetchone()

    if observation is None:
        flash("Observation not found.")
        return redirect(url_for("main.view_observations"))

    if request.method == "POST":
        observation_date = request.form.get("observation_date", "").strip()
        category = request.form.get("category", "").strip()
        description = request.form.get("description", "").strip()

        if not observation_date or not category or not description:
            flash("Please complete all required fields.")
            return redirect(url_for("main.edit_observation", observation_id=observation_id))

        db.execute("""
            UPDATE wellness_observations
            SET observation_date = ?, category = ?, description = ?
            WHERE id = ?
        """, (observation_date, category, description, observation_id))

        db.commit()
        flash("Wellness observation updated successfully!")
        return redirect(url_for("main.view_observations"))

    return render_template(
        "edit_observation.html",
        observation=observation
    )

@main.route("/observations/delete/<int:observation_id>", methods=["POST"])
def delete_observation(observation_id):
    db = get_db()

    observation = db.execute(
        "SELECT id FROM wellness_observations WHERE id = ?",
        (observation_id,)
    ).fetchone()

    if observation is None:
        flash("Observation not found.")
        return redirect(url_for("main.view_observations"))

    db.execute(
        "DELETE FROM wellness_observations WHERE id = ?",
        (observation_id,)
    )

    db.commit()
    flash("Wellness observation deleted successfully!")
    return redirect(url_for("main.view_observations"))