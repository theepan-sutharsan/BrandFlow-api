from flask import Blueprint

from app.controllers import dashboard_controller
from app.middleware import roles_required

dashboard_bp = Blueprint("dashboard", __name__, url_prefix="/api/me")


@dashboard_bp.get("/dashboard")
@roles_required("creator")
def get_dashboard():
    return dashboard_controller.get_dashboard()


@dashboard_bp.get("/dashboard/pdf")
@roles_required("creator")
def export_dashboard_pdf():
    return dashboard_controller.export_dashboard_pdf()
