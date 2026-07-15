from flask import Blueprint, request

from app.controllers import platform_controller
from app.middleware import roles_required

platforms_bp = Blueprint("platforms", __name__, url_prefix="/api/platforms")


@platforms_bp.get("")
@roles_required("admin", "creator")
def list_platforms():
    return platform_controller.get_platforms(
        q=request.args.get("q"),
        active=request.args.get("active"),
    )


@platforms_bp.get("/export")
@roles_required("admin")
def export_platforms():
    fmt = request.args.get("format", "csv")
    if fmt == "pdf":
        return platform_controller.export_platforms_pdf()
    return platform_controller.export_platforms_csv()


@platforms_bp.post("/import")
@roles_required("admin")
def import_platforms():
    return platform_controller.import_platforms_csv(request.files.get("file"))


@platforms_bp.get("/<int:platform_id>")
@roles_required("admin", "creator")
def get_platform(platform_id):
    return platform_controller.get_platform(platform_id)


@platforms_bp.post("")
@roles_required("admin")
def create_platform():
    return platform_controller.create_platform(request.get_json(silent=True) or {})


@platforms_bp.put("/<int:platform_id>")
@roles_required("admin")
def update_platform(platform_id):
    return platform_controller.update_platform(
        platform_id, request.get_json(silent=True) or {}
    )


@platforms_bp.delete("/<int:platform_id>")
@roles_required("admin")
def delete_platform(platform_id):
    return platform_controller.delete_platform(platform_id)
