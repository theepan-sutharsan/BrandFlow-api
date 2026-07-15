from flask_jwt_extended import current_user

from app.extensions import db
from app.models.content_request_model import ContentRequest
from app.models.content_item_model import ContentItem
from app.models.scheduled_post_model import ScheduledPost
from app.utils.pdf_utils import document_pdf_response


def get_dashboard():
    user_id = current_user.id

    requests = ContentRequest.query.filter_by(user_id=user_id).all()
    items = (
        db.session.query(ContentItem)
        .join(ContentRequest)
        .filter(ContentRequest.user_id == user_id)
        .all()
    )
    scheduled = (
        db.session.query(ScheduledPost)
        .join(ContentItem)
        .join(ContentRequest)
        .filter(ContentRequest.user_id == user_id)
        .order_by(ScheduledPost.scheduled_at)
        .all()
    )

    item_status_counts = {}
    for item in items:
        item_status_counts[item.status] = item_status_counts.get(item.status, 0) + 1

    request_status_counts = {}
    for req in requests:
        request_status_counts[req.status] = request_status_counts.get(req.status, 0) + 1

    upcoming = [p for p in scheduled if p.status in ("queued", "dispatched")]
    published = [p for p in scheduled if p.status == "published"]

    recent_requests = (
        ContentRequest.query.filter_by(user_id=user_id)
        .order_by(ContentRequest.created_at.desc())
        .limit(5)
        .all()
    )

    return {
        "dashboard": {
            "counts": {
                "total_requests": len(requests),
                "requests_by_status": request_status_counts,
                "items_by_status": item_status_counts,
                "upcoming_posts": len(upcoming),
                "published_posts": len(published),
            },
            "recent_requests": [r.to_dict() for r in recent_requests],
            "upcoming_posts": [p.to_dict(include_item=True) for p in upcoming[:10]],
            "published_posts": [p.to_dict(include_item=True) for p in published[:10]],
        }
    }, 200


def export_dashboard_pdf():
    result, _ = get_dashboard()
    dashboard = result["dashboard"]
    counts = dashboard["counts"]

    sections = [
        (
            "Summary",
            [
                ("Total Requests", counts["total_requests"]),
                ("Upcoming Posts", counts["upcoming_posts"]),
                ("Published Posts", counts["published_posts"]),
                ("Items by Status", str(counts["items_by_status"])),
            ],
        )
    ]

    recent_lines = []
    for req in dashboard["recent_requests"]:
        recent_lines.append(f"{req['topic']} ({req['status']})")
    sections.append(
        ("Recent Generations", [("Requests", "\n".join(recent_lines) or "None")])
    )

    upcoming_lines = []
    for post in dashboard["upcoming_posts"]:
        item = post.get("content_item", {})
        req = item.get("content_request", {})
        upcoming_lines.append(
            f"{req.get('topic', 'N/A')} — {post.get('scheduled_at', '')} ({post.get('status', '')})"
        )
    sections.append(
        ("Upcoming Posts", [("Schedule", "\n".join(upcoming_lines) or "None")])
    )

    return document_pdf_response(
        "dashboard-summary.pdf",
        f"Dashboard — {current_user.full_name}",
        sections,
    )
