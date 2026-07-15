from flask import Blueprint, request

from app.controllers import content_request_controller
from app.middleware import roles_required

content_requests_bp = Blueprint(
    "content_requests", __name__, url_prefix="/api/content-requests"
)


@content_requests_bp.get("")
@roles_required("creator", "admin")
def list_content_requests():
    return content_request_controller.get_content_requests(
        campaign_id=request.args.get("campaign_id", type=int),
        content_type=request.args.get("content_type"),
        status=request.args.get("status"),
    )


@content_requests_bp.get("/export")
@roles_required("creator", "admin")
def export_content_requests():
    return content_request_controller.export_content_requests_csv()


@content_requests_bp.post("/import")
@roles_required("creator")
def import_content_requests():
    return content_request_controller.import_content_requests_csv(request.files.get("file"))


@content_requests_bp.get("/<int:request_id>")
@roles_required("creator", "admin")
def get_content_request(request_id):
    return content_request_controller.get_content_request(request_id)


@content_requests_bp.get("/<int:request_id>/pdf")
@roles_required("creator", "admin")
def export_content_request_pdf(request_id):
    return content_request_controller.export_content_request_pdf(request_id)


@content_requests_bp.post("/<int:request_id>/generate")
@roles_required("creator")
def generate_pending_request(request_id):
    return content_request_controller.generate_pending_request(request_id)


@content_requests_bp.post("/<int:request_id>/regenerate")
@roles_required("creator")
def regenerate_request(request_id):
    return content_request_controller.regenerate_request(
        request_id, request.get_json(silent=True) or {}
    )


@content_requests_bp.delete("/<int:request_id>")
@roles_required("creator", "admin")
def delete_content_request(request_id):
    return content_request_controller.delete_content_request(request_id)
