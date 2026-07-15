from flask import Blueprint, request

from app.controllers import n8n_controller
from app.middleware import n8n_token_required

n8n_bp = Blueprint("n8n", __name__, url_prefix="/api/n8n")


@n8n_bp.get("/due-posts")
@n8n_token_required
def due_posts():
    return n8n_controller.get_due_posts()


@n8n_bp.patch("/posts/<int:post_id>/status")
@n8n_token_required
def update_post_status(post_id):
    return n8n_controller.update_post_status(
        post_id, request.get_json(silent=True) or {}
    )


@n8n_bp.post("/posts/<int:post_id>/metrics")
@n8n_token_required
def create_post_metrics(post_id):
    return n8n_controller.create_post_metrics(
        post_id, request.get_json(silent=True) or {}
    )
