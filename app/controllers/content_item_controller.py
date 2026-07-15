from flask_jwt_extended import current_user

from app.extensions import db
from app.models.content_item_model import ContentItem
from app.models.content_request_model import ContentRequest
from app.models.campaign_model import Campaign
from app.utils.csv_utils import rows_to_csv_response
from app.utils.pdf_utils import document_pdf_response, table_pdf_response

VALID_STATUSES = {"draft", "approved", "rejected"}


def _can_access_item(item):
    request = item.content_request
    if current_user.role == "admin":
        return True
    return request and request.user_id == current_user.id


def _item_query(platform_id=None, status=None, campaign_id=None):
    query = (
        db.session.query(ContentItem)
        .join(ContentRequest, ContentItem.content_request_id == ContentRequest.id)
    )
    if current_user.role != "admin":
        query = query.filter(ContentRequest.user_id == current_user.id)
    if platform_id:
        query = query.filter(ContentItem.platform_id == platform_id)
    if status:
        query = query.filter(ContentItem.status == status)
    if campaign_id:
        query = query.filter(ContentRequest.campaign_id == campaign_id)
    return query.order_by(ContentItem.created_at.desc())


def get_content_items(platform_id=None, status=None, campaign_id=None):
    items = _item_query(platform_id, status, campaign_id).all()
    return {
        "content_items": [i.to_dict(include_platform=True) for i in items],
    }, 200


def get_content_item(item_id):
    item = db.session.get(ContentItem, item_id)
    if not item:
        return {"error": "Content item not found."}, 404
    if not _can_access_item(item):
        return {"error": "Insufficient permissions."}, 403
    return {
        "content_item": item.to_dict(include_platform=True, include_request=True),
    }, 200


def update_content_item(item_id, data):
    item = db.session.get(ContentItem, item_id)
    if not item:
        return {"error": "Content item not found."}, 404
    if item.content_request.user_id != current_user.id:
        return {"error": "Insufficient permissions."}, 403

    if "body" in data:
        item.body = data["body"]
    if "hashtags" in data:
        item.hashtags = data["hashtags"]

    try:
        db.session.commit()
    except Exception:
        db.session.rollback()
        raise

    return {"message": "Content item updated.", "content_item": item.to_dict(include_platform=True)}, 200


def approve_content_item(item_id):
    item = db.session.get(ContentItem, item_id)
    if not item:
        return {"error": "Content item not found."}, 404
    if item.content_request.user_id != current_user.id:
        return {"error": "Insufficient permissions."}, 403

    item.status = "approved"
    try:
        db.session.commit()
    except Exception:
        db.session.rollback()
        raise

    return {"message": "Content item approved.", "content_item": item.to_dict(include_platform=True)}, 200


def reject_content_item(item_id):
    item = db.session.get(ContentItem, item_id)
    if not item:
        return {"error": "Content item not found."}, 404
    if item.content_request.user_id != current_user.id:
        return {"error": "Insufficient permissions."}, 403

    item.status = "rejected"
    try:
        db.session.commit()
    except Exception:
        db.session.rollback()
        raise

    return {"message": "Content item rejected.", "content_item": item.to_dict(include_platform=True)}, 200


def delete_content_item(item_id):
    item = db.session.get(ContentItem, item_id)
    if not item:
        return {"error": "Content item not found."}, 404
    if not _can_access_item(item):
        return {"error": "Insufficient permissions."}, 403

    try:
        db.session.delete(item)
        db.session.commit()
    except Exception:
        db.session.rollback()
        raise

    return {"message": "Content item deleted."}, 200


def export_content_item_pdf(item_id):
    item = db.session.get(ContentItem, item_id)
    if not item:
        return {"error": "Content item not found."}, 404
    if not _can_access_item(item):
        return {"error": "Insufficient permissions."}, 403

    request = item.content_request
    platform_name = item.platform.name if item.platform else "Unknown"

    sections = [
        (
            "Content Sheet",
            [
                ("Topic", request.topic if request else ""),
                ("Platform", platform_name),
                ("Content Type", request.content_type if request else ""),
                ("Language", request.language if request else ""),
                ("Status", item.status),
                ("Version", item.version),
                ("Body", item.body),
                ("Hashtags", item.hashtags or ""),
                ("Created", item.created_at.isoformat() if item.created_at else ""),
            ],
        )
    ]

    return document_pdf_response(
        f"content-item-{item_id}.pdf",
        f"Content Sheet — {platform_name}",
        sections,
    )


def export_content_items_csv():
    items = _item_query().all()
    headers = [
        "topic", "platform", "content_type", "language", "status",
        "version", "body", "hashtags", "created_at",
    ]
    rows = []
    for item in items:
        req = item.content_request
        platform_name = item.platform.slug if item.platform else ""
        rows.append([
            req.topic if req else "",
            platform_name,
            req.content_type if req else "",
            req.language if req else "",
            item.status,
            item.version,
            item.body,
            item.hashtags or "",
            item.created_at,
        ])
    return rows_to_csv_response("content-items-export.csv", headers, rows)


def export_content_items_pdf():
    items = _item_query().all()
    headers = ["Topic", "Platform", "Status", "Version", "Body"]
    rows = []
    for item in items:
        req = item.content_request
        platform_name = item.platform.name if item.platform else ""
        body_preview = (item.body[:80] + "...") if len(item.body) > 80 else item.body
        rows.append([
            req.topic if req else "",
            platform_name,
            item.status,
            item.version,
            body_preview,
        ])
    return table_pdf_response("content-items-export.pdf", "Content Items Export", headers, rows)
