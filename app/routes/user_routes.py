from flask import Blueprint, request

from app.controllers import user_controller
from app.middleware import roles_required

users_bp = Blueprint("users", __name__, url_prefix="/api/users")


@users_bp.get("")
@roles_required("admin")
def list_users():
    return user_controller.get_users(
        q=request.args.get("q"),
        role=request.args.get("role"),
        status=request.args.get("status"),
    )


@users_bp.get("/export")
@roles_required("admin")
def export_users():
    return user_controller.export_users_csv()


@users_bp.post("/import")
@roles_required("admin")
def import_users():
    file = request.files.get("file")
    return user_controller.import_users_csv(file)


@users_bp.get("/<int:user_id>")
@roles_required("admin", "creator")
def get_user(user_id):
    return user_controller.get_user(user_id)


@users_bp.put("/<int:user_id>")
@roles_required("admin", "creator")
def update_user(user_id):
    return user_controller.update_user(user_id, request.get_json(silent=True) or {})


@users_bp.patch("/<int:user_id>/status")
@roles_required("admin")
def patch_user_status(user_id):
    return user_controller.patch_user_status(user_id, request.get_json(silent=True) or {})


@users_bp.delete("/<int:user_id>")
@roles_required("admin")
def delete_user(user_id):
    return user_controller.delete_user(user_id)
