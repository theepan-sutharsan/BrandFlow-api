from flask import Blueprint, request

from app.controllers import scheduled_post_controller, prompt_template_controller
from app.middleware import roles_required

scheduled_posts_bp = Blueprint(
    "scheduled_posts", __name__, url_prefix="/api/scheduled-posts"
)


@scheduled_posts_bp.post("")
@roles_required("creator")
def create_scheduled_post():
    return scheduled_post_controller.create_scheduled_post(
        request.get_json(silent=True) or {}
    )


@scheduled_posts_bp.get("/my")
@roles_required("creator")
def my_scheduled_posts():
    return scheduled_post_controller.get_my_scheduled_posts(
        status=request.args.get("status"),
        from_date=request.args.get("from"),
        to_date=request.args.get("to"),
    )


@scheduled_posts_bp.get("/export")
@roles_required("creator", "admin")
def export_scheduled_posts():
    fmt = request.args.get("format", "csv")
    if fmt == "pdf":
        return scheduled_post_controller.export_scheduled_posts_pdf()
    return scheduled_post_controller.export_scheduled_posts_csv()


@scheduled_posts_bp.get("")
@roles_required("admin")
def list_scheduled_posts():
    return scheduled_post_controller.get_scheduled_posts()


@scheduled_posts_bp.get("/<int:post_id>")
@roles_required("creator", "admin")
def get_scheduled_post(post_id):
    return scheduled_post_controller.get_scheduled_post(post_id)


@scheduled_posts_bp.get("/<int:post_id>/metrics")
@roles_required("creator", "admin")
def get_post_metrics(post_id):
    return prompt_template_controller.get_scheduled_post_metrics(post_id)


@scheduled_posts_bp.put("/<int:post_id>")
@roles_required("creator")
def update_scheduled_post(post_id):
    return scheduled_post_controller.update_scheduled_post(
        post_id, request.get_json(silent=True) or {}
    )


@scheduled_posts_bp.patch("/<int:post_id>/cancel")
@roles_required("creator")
def cancel_scheduled_post(post_id):
    return scheduled_post_controller.cancel_scheduled_post(post_id)


@scheduled_posts_bp.post("/<int:post_id>/dispatch")
@roles_required("creator", "admin")
def dispatch_scheduled_post(post_id):
    return scheduled_post_controller.dispatch_scheduled_post(post_id)


@scheduled_posts_bp.delete("/<int:post_id>")
@roles_required("admin")
def delete_scheduled_post(post_id):
    return scheduled_post_controller.delete_scheduled_post(post_id)
