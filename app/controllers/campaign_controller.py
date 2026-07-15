from flask_jwt_extended import current_user

from app.extensions import db
from app.models.campaign_model import Campaign
from app.models.content_request_model import ContentRequest
from app.models.content_item_model import ContentItem
from app.models.scheduled_post_model import ScheduledPost
from app.utils.pdf_utils import document_pdf_response

VALID_STATUSES = {"active", "archived"}


def _validate_campaign_payload(data, user_id, campaign_id=None):
    errors = []
    if not data.get("name"):
        errors.append("name is required.")
    if data.get("status") and data["status"] not in VALID_STATUSES:
        errors.append(f"status must be one of: {', '.join(VALID_STATUSES)}.")

    if data.get("name"):
        existing = Campaign.query.filter_by(user_id=user_id, name=data["name"].strip()).first()
        if existing and existing.id != campaign_id:
            errors.append("name already exists for this user.")

    return errors


def _can_access(campaign):
    if current_user.role == "admin":
        return True
    return campaign.user_id == current_user.id


def get_campaigns(status=None):
    query = Campaign.query
    if current_user.role != "admin":
        query = query.filter_by(user_id=current_user.id)
    if status:
        query = query.filter_by(status=status)
    campaigns = query.order_by(Campaign.created_at.desc()).all()
    return {"campaigns": [c.to_dict() for c in campaigns]}, 200


def get_campaign(campaign_id):
    campaign = db.session.get(Campaign, campaign_id)
    if not campaign:
        return {"error": "Campaign not found."}, 404
    if not _can_access(campaign):
        return {"error": "Insufficient permissions."}, 403
    return {"campaign": campaign.to_dict()}, 200


def create_campaign(data):
    errors = _validate_campaign_payload(data, current_user.id)
    if errors:
        return {"errors": errors}, 400

    campaign = Campaign(
        user_id=current_user.id,
        name=data["name"].strip(),
        description=data.get("description"),
        status=data.get("status", "active"),
    )
    try:
        db.session.add(campaign)
        db.session.commit()
    except Exception:
        db.session.rollback()
        raise

    return {"message": "Campaign created.", "campaign": campaign.to_dict()}, 201


def update_campaign(campaign_id, data):
    campaign = db.session.get(Campaign, campaign_id)
    if not campaign:
        return {"error": "Campaign not found."}, 404
    if campaign.user_id != current_user.id:
        return {"error": "Insufficient permissions."}, 403

    errors = _validate_campaign_payload(data, current_user.id, campaign_id)
    if errors:
        return {"errors": errors}, 400

    if "name" in data:
        campaign.name = data["name"].strip()
    if "description" in data:
        campaign.description = data["description"]
    if "status" in data:
        campaign.status = data["status"]

    try:
        db.session.commit()
    except Exception:
        db.session.rollback()
        raise

    return {"message": "Campaign updated.", "campaign": campaign.to_dict()}, 200


def archive_campaign(campaign_id):
    campaign = db.session.get(Campaign, campaign_id)
    if not campaign:
        return {"error": "Campaign not found."}, 404
    if campaign.user_id != current_user.id:
        return {"error": "Insufficient permissions."}, 403

    campaign.status = "archived"
    try:
        db.session.commit()
    except Exception:
        db.session.rollback()
        raise

    return {"message": "Campaign archived.", "campaign": campaign.to_dict()}, 200


def delete_campaign(campaign_id):
    campaign = db.session.get(Campaign, campaign_id)
    if not campaign:
        return {"error": "Campaign not found."}, 404
    if not _can_access(campaign):
        return {"error": "Insufficient permissions."}, 403

    try:
        db.session.delete(campaign)
        db.session.commit()
    except Exception:
        db.session.rollback()
        raise

    return {"message": "Campaign deleted."}, 200


def export_campaign_pdf(campaign_id):
    campaign = db.session.get(Campaign, campaign_id)
    if not campaign:
        return {"error": "Campaign not found."}, 404
    if not _can_access(campaign):
        return {"error": "Insufficient permissions."}, 403

    requests = ContentRequest.query.filter_by(campaign_id=campaign_id).all()
    sections = [
        (
            "Campaign Details",
            [
                ("Name", campaign.name),
                ("Description", campaign.description or ""),
                ("Status", campaign.status),
                ("Created", campaign.created_at.isoformat() if campaign.created_at else ""),
            ],
        )
    ]

    for req in requests:
        items = ContentItem.query.filter_by(content_request_id=req.id).all()
        variant_lines = []
        for item in items:
            platform_name = item.platform.name if item.platform else "Unknown"
            scheduled = ScheduledPost.query.filter_by(content_item_id=item.id).first()
            sched_status = scheduled.status if scheduled else "not scheduled"
            variant_lines.append(
                f"{platform_name} v{item.version}: {item.status} | schedule: {sched_status}"
            )
        sections.append(
            (
                f"Request: {req.topic}",
                [
                    ("Content Type", req.content_type),
                    ("Language", req.language),
                    ("Status", req.status),
                    ("Variants", "\n".join(variant_lines) if variant_lines else "None"),
                ],
            )
        )

    return document_pdf_response(
        f"campaign-{campaign_id}-report.pdf",
        f"Campaign Report: {campaign.name}",
        sections,
    )
