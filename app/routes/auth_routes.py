from flask import Blueprint, request
from flask_jwt_extended import jwt_required

from app.controllers import auth_controller
from app.middleware import roles_required

auth_bp = Blueprint("auth", __name__, url_prefix="/api/auth")


@auth_bp.post("/register")
def register():
    return auth_controller.register(request.get_json(silent=True) or {})


@auth_bp.post("/login")
def login():
    return auth_controller.login(request.get_json(silent=True) or {})


@auth_bp.post("/logout")
@jwt_required()
def logout():
    return auth_controller.logout()


@auth_bp.get("/profile")
@jwt_required()
def get_profile():
    return auth_controller.get_profile()


@auth_bp.put("/profile")
@jwt_required()
def update_profile():
    return auth_controller.update_profile(request.get_json(silent=True) or {})
