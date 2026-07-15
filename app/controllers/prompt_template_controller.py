from flask_jwt_extended import current_user

from app.extensions import db
from app.models.prompt_template_model import PromptTemplate
from app.models.scheduled_post_model import ScheduledPost
from app.models.post_metric_model import PostMetric

VALID_CONTENT_TYPES = {"caption", "script", "ad_copy", "blog_post", "hashtags"}


def _validate_prompt_template_payload(data):
    errors = []
    if not data.get("name"):
        errors.append("name is required.")
    if not data.get("content_type"):
        errors.append("content_type is required.")
    elif data["content_type"] not in VALID_CONTENT_TYPES:
        errors.append(f"content_type must be one of: {', '.join(VALID_CONTENT_TYPES)}.")
    if not data.get("prompt_text"):
        errors.append("prompt_text is required.")
    return errors


def get_prompt_templates(q=None, content_type=None):
    query = PromptTemplate.query.filter(
        db.or_(
            PromptTemplate.user_id == current_user.id,
            PromptTemplate.is_public.is_(True),
        )
    )
    if q:
        like = f"%{q}%"
        query = query.filter(
            db.or_(PromptTemplate.name.ilike(like), PromptTemplate.prompt_text.ilike(like))
        )
    if content_type:
        query = query.filter_by(content_type=content_type)
    templates = query.order_by(PromptTemplate.created_at.desc()).all()
    return {"prompt_templates": [t.to_dict() for t in templates]}, 200


def create_prompt_template(data):
    errors = _validate_prompt_template_payload(data)
    if errors:
        return {"errors": errors}, 400

    template = PromptTemplate(
        user_id=current_user.id,
        name=data["name"].strip(),
        content_type=data["content_type"],
        prompt_text=data["prompt_text"],
        is_public=bool(data.get("is_public", False)),
    )
    try:
        db.session.add(template)
        db.session.commit()
    except Exception:
        db.session.rollback()
        raise

    return {"message": "Prompt template created.", "prompt_template": template.to_dict()}, 201


def update_prompt_template(template_id, data):
    template = db.session.get(PromptTemplate, template_id)
    if not template:
        return {"error": "Prompt template not found."}, 404
    if template.user_id != current_user.id:
        return {"error": "Insufficient permissions."}, 403

    errors = _validate_prompt_template_payload(data)
    if errors:
        return {"errors": errors}, 400

    template.name = data["name"].strip()
    template.content_type = data["content_type"]
    template.prompt_text = data["prompt_text"]
    if "is_public" in data:
        template.is_public = bool(data["is_public"])

    try:
        db.session.commit()
    except Exception:
        db.session.rollback()
        raise

    return {"message": "Prompt template updated.", "prompt_template": template.to_dict()}, 200


def delete_prompt_template(template_id):
    template = db.session.get(PromptTemplate, template_id)
    if not template:
        return {"error": "Prompt template not found."}, 404
    if template.user_id != current_user.id and current_user.role != "admin":
        return {"error": "Insufficient permissions."}, 403

    try:
        db.session.delete(template)
        db.session.commit()
    except Exception:
        db.session.rollback()
        raise

    return {"message": "Prompt template deleted."}, 200


def get_scheduled_post_metrics(post_id):
    post = db.session.get(ScheduledPost, post_id)
    if not post:
        return {"error": "Scheduled post not found."}, 404

    item = post.content_item
    if current_user.role != "admin":
        if not item or item.content_request.user_id != current_user.id:
            return {"error": "Insufficient permissions."}, 403

    metrics = (
        PostMetric.query.filter_by(scheduled_post_id=post_id)
        .order_by(PostMetric.fetched_at.desc())
        .all()
    )
    return {"metrics": [m.to_dict() for m in metrics]}, 200
