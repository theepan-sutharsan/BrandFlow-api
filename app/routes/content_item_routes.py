from flask import Blueprint, request

from app.controllers import content_item_controller
from app.middleware import roles_required

content_items_bp = Blueprint("content_items", __name__, url_prefix="/api/content-items")


@content_items_bp.get("")
@roles_required("creator", "admin")
def list_content_items():
    return content_item_controller.get_content_items(
        platform_id=request.args.get("platform_id", type=int),
        status=request.args.get("status"),
        campaign_id=request.args.get("campaign_id", type=int),
    )


@content_items_bp.get("/export")
@roles_required("creator", "admin")
def export_content_items():
    fmt = request.args.get("format", "csv")
    if fmt == "pdf":
        return content_item_controller.export_content_items_pdf()
    return content_item_controller.export_content_items_csv()


@content_items_bp.get("/<int:item_id>")
@roles_required("creator", "admin")
def get_content_item(item_id):
    return content_item_controller.get_content_item(item_id)


@content_items_bp.get("/<int:item_id>/pdf")
@roles_required("creator", "admin")
def export_content_item_pdf(item_id):
    return content_item_controller.export_content_item_pdf(item_id)


@content_items_bp.put("/<int:item_id>")
@roles_required("creator")
def update_content_item(item_id):
    return content_item_controller.update_content_item(
        item_id, request.get_json(silent=True) or {}
    )


@content_items_bp.patch("/<int:item_id>/approve")
@roles_required("creator")
def approve_content_item(item_id):
    return content_item_controller.approve_content_item(item_id)


@content_items_bp.patch("/<int:item_id>/reject")
@roles_required("creator")
def reject_content_item(item_id):
    return content_item_controller.reject_content_item(item_id)


@content_items_bp.delete("/<int:item_id>")
@roles_required("creator", "admin")
def delete_content_item(item_id):
    return content_item_controller.delete_content_item(item_id)
