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
