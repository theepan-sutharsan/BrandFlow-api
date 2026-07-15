from flask import Blueprint, request

from app.controllers import content_request_controller
from app.middleware import roles_required

generate_bp = Blueprint("generate", __name__, url_prefix="/api/generate")


@generate_bp.post("")
@roles_required("creator")
def generate_content():
    return content_request_controller.generate_content(request.get_json(silent=True) or {})
