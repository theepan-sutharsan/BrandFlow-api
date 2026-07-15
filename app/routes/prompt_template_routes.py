from flask import Blueprint, request

from app.controllers import prompt_template_controller
from app.middleware import roles_required

prompt_templates_bp = Blueprint(
    "prompt_templates", __name__, url_prefix="/api/prompt-templates"
)


@prompt_templates_bp.get("")
@roles_required("creator")
def list_prompt_templates():
    return prompt_template_controller.get_prompt_templates(
        q=request.args.get("q"),
        content_type=request.args.get("content_type"),
    )


@prompt_templates_bp.post("")
@roles_required("creator")
def create_prompt_template():
    return prompt_template_controller.create_prompt_template(
        request.get_json(silent=True) or {}
    )


@prompt_templates_bp.put("/<int:template_id>")
@roles_required("creator")
def update_prompt_template(template_id):
    return prompt_template_controller.update_prompt_template(
        template_id, request.get_json(silent=True) or {}
    )


@prompt_templates_bp.delete("/<int:template_id>")
@roles_required("creator", "admin")
def delete_prompt_template(template_id):
    return prompt_template_controller.delete_prompt_template(template_id)
