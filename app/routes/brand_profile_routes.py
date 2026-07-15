from flask import Blueprint, request

from app.controllers import brand_profile_controller
from app.middleware import roles_required

brand_profiles_bp = Blueprint("brand_profiles", __name__, url_prefix="/api/brand-profiles")


@brand_profiles_bp.get("")
@roles_required("creator")
def list_brand_profiles():
    return brand_profile_controller.get_brand_profiles()


@brand_profiles_bp.get("/export")
@roles_required("creator")
def export_brand_profiles():
    return brand_profile_controller.export_brand_profiles_csv()


@brand_profiles_bp.post("/import")
@roles_required("creator")
def import_brand_profiles():
    return brand_profile_controller.import_brand_profiles_csv(request.files.get("file"))


@brand_profiles_bp.post("")
@roles_required("creator")
def create_brand_profile():
    return brand_profile_controller.create_brand_profile(request.get_json(silent=True) or {})


@brand_profiles_bp.get("/<int:profile_id>")
@roles_required("creator", "admin")
def get_brand_profile(profile_id):
    return brand_profile_controller.get_brand_profile(profile_id)


@brand_profiles_bp.put("/<int:profile_id>")
@roles_required("creator")
def update_brand_profile(profile_id):
    return brand_profile_controller.update_brand_profile(
        profile_id, request.get_json(silent=True) or {}
    )


@brand_profiles_bp.patch("/<int:profile_id>/default")
@roles_required("creator")
def set_default_brand_profile(profile_id):
    return brand_profile_controller.set_default_brand_profile(profile_id)


@brand_profiles_bp.delete("/<int:profile_id>")
@roles_required("creator", "admin")
def delete_brand_profile(profile_id):
    return brand_profile_controller.delete_brand_profile(profile_id)
