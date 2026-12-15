import os
from flask import Flask


def create_app(test_config=None):
    app = Flask(__name__)

    app.config["SECRET_KEY"] = os.environ.get(
        "SECRET_KEY", "dev-only-change-this-secret"
    )

    app.config["DATABASE"] = os.path.join(
        app.instance_path, "pets.db"
    )

    app.config["UPLOAD_FOLDER"] = os.path.join(
        app.static_folder, "uploads", "pets"
    )

    app.config["MAX_CONTENT_LENGTH"] = 5 * 1024 * 1024

    if test_config is not None:
        app.config.update(test_config)

    os.makedirs(app.instance_path, exist_ok=True)
    os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)

    from app.db import init_db, close_db

    with app.app_context():
        init_db()

    app.teardown_appcontext(close_db)

    from app.routes import main
    app.register_blueprint(main)

    return app
