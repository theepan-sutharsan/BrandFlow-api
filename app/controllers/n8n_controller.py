from datetime import datetime

from app.extensions import db
from app.models.scheduled_post_model import ScheduledPost
from app.models.post_metric_model import PostMetric
from app.utils import utc_now


def get_due_posts():
    now = utc_now()
    due_posts = (
        ScheduledPost.query.filter(
            ScheduledPost.status == "queued",
            ScheduledPost.scheduled_at <= now,
        )
        .order_by(ScheduledPost.scheduled_at)
        .all()
    )

    result = []
    for post in due_posts:
        post.status = "dispatched"
        item = post.content_item
        req = item.content_request if item else None
        platform = item.platform if item else None
        result.append({
            "scheduled_post_id": post.id,
            "platform": platform.slug if platform else "",
            "topic": req.topic if req else "",
            "body": item.body if item else "",
            "hashtags": item.hashtags if item else "",
            "language": req.language if req else "",
            "scheduled_at": post.scheduled_at.isoformat() if post.scheduled_at else None,
        })

    try:
        db.session.commit()
    except Exception:
        db.session.rollback()
        raise

    return {"due_posts": result}, 200


def update_post_status(post_id, data):
    post = db.session.get(ScheduledPost, post_id)
    if not post:
        return {"error": "Scheduled post not found."}, 404

    status = data.get("status")
    if status not in ("published", "failed"):
        return {"errors": ["status must be 'published' or 'failed'."]}, 400

    post.status = status
    if status == "published":
        post.published_url = data.get("published_url")
        post.published_at = utc_now()
        post.n8n_execution_id = data.get("n8n_execution_id")
        post.error_message = None
    else:
        post.error_message = data.get("error_message", "Publish failed.")
        post.published_url = None

    try:
        db.session.commit()
    except Exception:
        db.session.rollback()
        raise

    return {"message": "Post status updated.", "scheduled_post": post.to_dict()}, 200


def create_post_metrics(post_id, data):
    post = db.session.get(ScheduledPost, post_id)
    if not post:
        return {"error": "Scheduled post not found."}, 404

    metric = PostMetric(
        scheduled_post_id=post_id,
        likes=int(data.get("likes", 0)),
        comments=int(data.get("comments", 0)),
        shares=int(data.get("shares", 0)),
        views=int(data.get("views", 0)),
        fetched_at=utc_now(),
    )
    try:
        db.session.add(metric)
        db.session.commit()
    except Exception:
        db.session.rollback()
        raise

    return {"message": "Metrics recorded.", "metric": metric.to_dict()}, 201
