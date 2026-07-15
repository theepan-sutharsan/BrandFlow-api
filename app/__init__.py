from datetime import timedelta

from flask import Flask, jsonify
from flask_jwt_extended import JWTManager
from sqlalchemy.exc import OperationalError, ProgrammingError

from app.config import Config
from app.extensions import db, jwt
from app.routes import register_blueprints


def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)
    app.config["JWT_ACCESS_TOKEN_EXPIRES"] = timedelta(
        minutes=Config.JWT_ACCESS_TOKEN_EXPIRES_MINUTES
    )

    db.init_app(app)
    jwt.init_app(app)

    @jwt.user_lookup_loader
    def user_lookup_callback(_jwt_header, jwt_data):
        from app.models.user_model import User

        identity = jwt_data["sub"]
        return db.session.get(User, int(identity))

    register_blueprints(app)

    @app.errorhandler(OperationalError)
    @app.errorhandler(ProgrammingError)
    def handle_db_error(error):
        db.session.rollback()
        return jsonify({"error": "Database connection error.", "details": str(error)}), 503

    @app.errorhandler(404)
    def handle_not_found(error):
        return jsonify({"error": "Resource not found."}), 404

    @app.errorhandler(500)
    def handle_server_error(error):
        db.session.rollback()
        return jsonify({"error": "Internal server error."}), 500

    with app.app_context():
        import importlib

        importlib.import_module("app.models")

        db.create_all()

    return app
