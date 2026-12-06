import os
from pathlib import Path
from urllib.parse import urlsplit

from flask import Flask
from flask_cors import CORS
from flask_migrate import Migrate
from flask_restx import Api

from app.exception import AppError, NotFoundError, ValidationError
from app.models.patient import db
from app.resources.patient_resource import ns as patient_ns

try:
    from dotenv import load_dotenv

    root_env = Path(__file__).resolve().parent.parent.parent.parent
    load_dotenv(root_env, override=False)
    load_dotenv(Path("/etc/secrets/.env"), override=False)
except ImportError:
    pass

migrate = Migrate()


def create_app():
    app = Flask(__name__)

    cors_origins = os.getenv("CORS_ORIGINS")
    allowed_origins = [
        o.strip().strip('"').strip("'").rstrip("/")
        for o in cors_origins.split(",")
        if o.strip()
    ]
    CORS(app, origins=allowed_origins)

    database_uri = os.getenv("DATABASE_URL")
    if not database_uri:
        db_user = os.getenv("POSTGRES_USER")
        db_password = os.getenv("POSTGRES_PASSWORD")
        db_host = os.getenv("POSTGRES_HOST") or os.getenv("DB_HOST", "db")
        db_port = os.getenv("POSTGRES_PORT") or os.getenv("DB_PORT", "5432")
        db_name = os.getenv("POSTGRES_DB")
        database_uri = (
            f"postgresql://{db_user}:{db_password}@{db_host}:{db_port}/{db_name}"
        )

    app.config["SQLALCHEMY_DATABASE_URI"] = database_uri
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
    app.config["SQLALCHEMY_ENGINE_OPTIONS"] = {
        "pool_pre_ping": True,
        "pool_recycle": 300,
    }
    app.config["SECRET_KEY"] = os.getenv("SECRET_KEY")

    db.init_app(app)
    migrate.init_app(app, db)

    api = Api(
        app,
        title="Patient Management API",
        description="API for managing patient records",
    )

    @api.errorhandler(ValidationError)
    @api.errorhandler(NotFoundError)
    @api.errorhandler(AppError)
    def handle_app_error(error):
        payload = {"message": error.message}
        if error.errors:
            payload["errors"] = error.errors
        return payload, error.status_code

    api.add_namespace(patient_ns)

    return app
