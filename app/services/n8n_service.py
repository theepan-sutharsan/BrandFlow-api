import requests

from app.config import Config


def build_dispatch_payload(scheduled_post):
    item = scheduled_post.content_item
    request = item.content_request
    platform = item.platform

    return {
        "scheduled_post_id": scheduled_post.id,
        "platform": platform.slug if platform else "",
        "topic": request.topic if request else "",
        "body": item.body,
        "hashtags": item.hashtags or "",
        "language": request.language if request else "english",
        "scheduled_at": (
            scheduled_post.scheduled_at.isoformat() if scheduled_post.scheduled_at else None
        ),
    }


def dispatch(scheduled_post):
    payload = build_dispatch_payload(scheduled_post)

    if not Config.N8N_WEBHOOK_URL:
        return {"mock": True, "payload": payload}

    response = requests.post(
        Config.N8N_WEBHOOK_URL,
        json=payload,
        headers={"Content-Type": "application/json"},
        timeout=30,
    )
    response.raise_for_status()
    return response.json() if response.content else {"status": "dispatched"}
