import os
from flask import Flask


def create_app():
    app = Flask(__name__)

    app.config["SECRET_KEY"] = os.environ.get(
    "SECRET_KEY", "dev-only-change-this-secret"
    )

    app.config["DATABASE"] = os.path.join(
        app.instance_path, "pets.db"
    )

    os.makedirs(app.instance_path, exist_ok=True)

    from app.db import init_db, close_db

    with app.app_context():
        init_db()

    app.teardown_appcontext(close_db)

    from app.routes import main
    app.register_blueprint(main)

    return app


