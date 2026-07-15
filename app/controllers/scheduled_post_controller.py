from datetime import datetime

from flask_jwt_extended import current_user

from app.extensions import db
from app.models.content_item_model import ContentItem
from app.models.content_request_model import ContentRequest
from app.models.scheduled_post_model import ScheduledPost
from app.services import n8n_service
from app.utils import utc_now
from app.utils.csv_utils import rows_to_csv_response
from app.utils.pdf_utils import table_pdf_response

VALID_STATUSES = {"queued", "dispatched", "published", "failed", "cancelled"}


def _parse_datetime(value):
    if isinstance(value, datetime):
        return value
    if isinstance(value, str):
        try:
            return datetime.fromisoformat(value.replace("Z", ""))
        except ValueError:
            return None
    return None


def _can_access_post(post):
    item = post.content_item
    if not item or not item.content_request:
        return current_user.role == "admin"
    if current_user.role == "admin":
        return True
    return item.content_request.user_id == current_user.id


def _post_query(scope="all"):
    query = (
        db.session.query(ScheduledPost)
        .join(ContentItem, ScheduledPost.content_item_id == ContentItem.id)
        .join(ContentRequest, ContentItem.content_request_id == ContentRequest.id)
    )
    if scope == "mine" or current_user.role != "admin":
        query = query.filter(ContentRequest.user_id == current_user.id)
    return query


def create_scheduled_post(data):
    content_item_id = data.get("content_item_id")
    scheduled_at = _parse_datetime(data.get("scheduled_at"))

    if not content_item_id:
        return {"errors": ["content_item_id is required."]}, 400
    if not scheduled_at:
        return {"errors": ["scheduled_at is required and must be a valid datetime."]}, 400

    item = db.session.get(ContentItem, content_item_id)
    if not item:
        return {"error": "Content item not found."}, 404
    if item.content_request.user_id != current_user.id:
        return {"error": "Insufficient permissions."}, 403
    if item.status != "approved":
        return {"error": "Only approved content items can be scheduled."}, 400

    existing = ScheduledPost.query.filter_by(content_item_id=content_item_id).first()
    if existing:
        return {"error": "This content item is already scheduled."}, 409

    post = ScheduledPost(
        content_item_id=content_item_id,
        scheduled_at=scheduled_at,
        status="queued",
    )
    try:
        db.session.add(post)
        db.session.commit()
    except Exception:
        db.session.rollback()
        raise

    return {"message": "Post scheduled.", "scheduled_post": post.to_dict(include_item=True)}, 201


def get_my_scheduled_posts(status=None, from_date=None, to_date=None):
    query = _post_query(scope="mine")
    if status:
        query = query.filter(ScheduledPost.status == status)
    if from_date:
        dt = _parse_datetime(from_date)
        if dt:
            query = query.filter(ScheduledPost.scheduled_at >= dt)
    if to_date:
        dt = _parse_datetime(to_date)
        if dt:
            query = query.filter(ScheduledPost.scheduled_at <= dt)
    posts = query.order_by(ScheduledPost.scheduled_at).all()
    return {"scheduled_posts": [p.to_dict(include_item=True) for p in posts]}, 200


def get_scheduled_posts():
    posts = _post_query(scope="all").order_by(ScheduledPost.scheduled_at.desc()).all()
    return {"scheduled_posts": [p.to_dict(include_item=True) for p in posts]}, 200


def get_scheduled_post(post_id):
    post = db.session.get(ScheduledPost, post_id)
    if not post:
        return {"error": "Scheduled post not found."}, 404
    if not _can_access_post(post):
        return {"error": "Insufficient permissions."}, 403
    return {"scheduled_post": post.to_dict(include_item=True)}, 200


def update_scheduled_post(post_id, data):
    post = db.session.get(ScheduledPost, post_id)
    if not post:
        return {"error": "Scheduled post not found."}, 404
    if post.content_item.content_request.user_id != current_user.id:
        return {"error": "Insufficient permissions."}, 403
    if post.status not in ("queued",):
        return {"error": "Only queued posts can be rescheduled."}, 400

    scheduled_at = _parse_datetime(data.get("scheduled_at"))
    if not scheduled_at:
        return {"errors": ["scheduled_at is required."]}, 400

    post.scheduled_at = scheduled_at
    try:
        db.session.commit()
    except Exception:
        db.session.rollback()
        raise

    return {"message": "Post rescheduled.", "scheduled_post": post.to_dict(include_item=True)}, 200


def cancel_scheduled_post(post_id):
    post = db.session.get(ScheduledPost, post_id)
    if not post:
        return {"error": "Scheduled post not found."}, 404
    if post.content_item.content_request.user_id != current_user.id:
        return {"error": "Insufficient permissions."}, 403
    if post.status not in ("queued", "dispatched"):
        return {"error": "Post cannot be cancelled in its current status."}, 400

    post.status = "cancelled"
    try:
        db.session.commit()
    except Exception:
        db.session.rollback()
        raise

    return {"message": "Post cancelled.", "scheduled_post": post.to_dict(include_item=True)}, 200


def dispatch_scheduled_post(post_id):
    post = db.session.get(ScheduledPost, post_id)
    if not post:
        return {"error": "Scheduled post not found."}, 404
    if not _can_access_post(post):
        return {"error": "Insufficient permissions."}, 403
    if post.status not in ("queued",):
        return {"error": "Only queued posts can be dispatched."}, 400

    try:
        n8n_service.dispatch(post)
        post.status = "dispatched"
        db.session.commit()
    except Exception as exc:
        db.session.rollback()
        post = db.session.get(ScheduledPost, post_id)
        post.status = "failed"
        post.error_message = str(exc)
        db.session.commit()
        return {"error": "Dispatch to n8n failed."}, 502

    return {"message": "Post dispatched to n8n.", "scheduled_post": post.to_dict(include_item=True)}, 200


def delete_scheduled_post(post_id):
    post = db.session.get(ScheduledPost, post_id)
    if not post:
        return {"error": "Scheduled post not found."}, 404

    try:
        db.session.delete(post)
        db.session.commit()
    except Exception:
        db.session.rollback()
        raise

    return {"message": "Scheduled post deleted."}, 200


def export_scheduled_posts_csv():
    posts = _post_query().order_by(ScheduledPost.scheduled_at).all()
    headers = ["topic", "platform", "scheduled_at", "status", "published_url", "published_at"]
    rows = []
    for post in posts:
        item = post.content_item
        req = item.content_request if item else None
        platform = item.platform.slug if item and item.platform else ""
        rows.append([
            req.topic if req else "",
            platform,
            post.scheduled_at,
            post.status,
            post.published_url or "",
            post.published_at or "",
        ])
    return rows_to_csv_response("scheduled-posts-export.csv", headers, rows)


def export_scheduled_posts_pdf():
    posts = _post_query().order_by(ScheduledPost.scheduled_at).all()
    headers = ["Topic", "Platform", "Scheduled At", "Status", "Published URL"]
    rows = []
    for post in posts:
        item = post.content_item
        req = item.content_request if item else None
        platform = item.platform.name if item and item.platform else ""
        rows.append([
            req.topic if req else "",
            platform,
            post.scheduled_at.isoformat() if post.scheduled_at else "",
            post.status,
            post.published_url or "",
        ])
    return table_pdf_response(
        "scheduled-posts-calendar.pdf", "Content Calendar", headers, rows
    )
