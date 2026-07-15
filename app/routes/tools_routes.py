from flask import Blueprint, request

from app.controllers import content_request_controller
from app.middleware import roles_required

tools_bp = Blueprint("tools", __name__, url_prefix="/api/tools")


@tools_bp.post("/script-to-captions")
@roles_required("creator")
def script_to_captions():
    return content_request_controller.script_to_captions(request.get_json(silent=True) or {})


@tools_bp.post("/hashtags")
@roles_required("creator")
def hashtags():
    return content_request_controller.hashtag_tool(request.get_json(silent=True) or {})
