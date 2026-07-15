from flask import Blueprint, request

from app.controllers import campaign_controller
from app.middleware import roles_required

campaigns_bp = Blueprint("campaigns", __name__, url_prefix="/api/campaigns")


@campaigns_bp.get("")
@roles_required("creator", "admin")
def list_campaigns():
    return campaign_controller.get_campaigns(status=request.args.get("status"))


@campaigns_bp.post("")
@roles_required("creator")
def create_campaign():
    return campaign_controller.create_campaign(request.get_json(silent=True) or {})


@campaigns_bp.get("/<int:campaign_id>")
@roles_required("creator", "admin")
def get_campaign(campaign_id):
    return campaign_controller.get_campaign(campaign_id)


@campaigns_bp.get("/<int:campaign_id>/pdf")
@roles_required("creator", "admin")
def export_campaign_pdf(campaign_id):
    return campaign_controller.export_campaign_pdf(campaign_id)


@campaigns_bp.put("/<int:campaign_id>")
@roles_required("creator")
def update_campaign(campaign_id):
    return campaign_controller.update_campaign(
        campaign_id, request.get_json(silent=True) or {}
    )


@campaigns_bp.patch("/<int:campaign_id>/archive")
@roles_required("creator")
def archive_campaign(campaign_id):
    return campaign_controller.archive_campaign(campaign_id)


@campaigns_bp.delete("/<int:campaign_id>")
@roles_required("creator", "admin")
def delete_campaign(campaign_id):
    return campaign_controller.delete_campaign(campaign_id)
