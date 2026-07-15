from flask_jwt_extended import current_user

from app.extensions import db
from app.models.platform_model import Platform
from app.utils.csv_utils import parse_csv_file, rows_to_csv_response
from app.utils.pdf_utils import table_pdf_response

REQUIRED_IMPORT_COLUMNS = ["name", "slug", "max_length", "hashtag_limit"]


def _validate_platform_payload(data, platform_id=None):
    errors = []
    if not data.get("name"):
        errors.append("name is required.")
    if not data.get("slug"):
        errors.append("slug is required.")
    if data.get("max_length") is None:
        errors.append("max_length is required.")
    elif not str(data.get("max_length", "")).isdigit():
        errors.append("max_length must be an integer.")
    if data.get("hashtag_limit") is None:
        errors.append("hashtag_limit is required.")
    elif not str(data.get("hashtag_limit", "")).isdigit():
        errors.append("hashtag_limit must be an integer.")

    if data.get("name"):
        existing = Platform.query.filter_by(name=data["name"].strip()).first()
        if existing and existing.id != platform_id:
            errors.append("name already exists.")
    if data.get("slug"):
        existing = Platform.query.filter_by(slug=data["slug"].strip().lower()).first()
        if existing and existing.id != platform_id:
            errors.append("slug already exists.")

    return errors


def get_platforms(q=None, active=None):
    query = Platform.query
    if q:
        like = f"%{q}%"
        query = query.filter(
            db.or_(Platform.name.ilike(like), Platform.slug.ilike(like))
        )
    if active is not None:
        is_active = active.lower() in ("true", "1")
        query = query.filter_by(is_active=is_active)
    platforms = query.order_by(Platform.name).all()
    return {"platforms": [p.to_dict() for p in platforms]}, 200


def get_platform(platform_id):
    platform = db.session.get(Platform, platform_id)
    if not platform:
        return {"error": "Platform not found."}, 404
    return {"platform": platform.to_dict()}, 200


def create_platform(data):
    errors = _validate_platform_payload(data)
    if errors:
        return {"errors": errors}, 400

    platform = Platform(
        name=data["name"].strip(),
        slug=data["slug"].strip().lower(),
        max_length=int(data["max_length"]),
        hashtag_limit=int(data["hashtag_limit"]),
        is_active=data.get("is_active", True),
    )
    try:
        db.session.add(platform)
        db.session.commit()
    except Exception:
        db.session.rollback()
        raise

    return {"message": "Platform created.", "platform": platform.to_dict()}, 201


def update_platform(platform_id, data):
    platform = db.session.get(Platform, platform_id)
    if not platform:
        return {"error": "Platform not found."}, 404

    errors = _validate_platform_payload(data, platform_id)
    if errors:
        return {"errors": errors}, 400

    if "name" in data:
        platform.name = data["name"].strip()
    if "slug" in data:
        platform.slug = data["slug"].strip().lower()
    if "max_length" in data:
        platform.max_length = int(data["max_length"])
    if "hashtag_limit" in data:
        platform.hashtag_limit = int(data["hashtag_limit"])
    if "is_active" in data:
        platform.is_active = bool(data["is_active"])

    try:
        db.session.commit()
    except Exception:
        db.session.rollback()
        raise

    return {"message": "Platform updated.", "platform": platform.to_dict()}, 200


def delete_platform(platform_id):
    platform = db.session.get(Platform, platform_id)
    if not platform:
        return {"error": "Platform not found."}, 404

    try:
        db.session.delete(platform)
        db.session.commit()
    except Exception:
        db.session.rollback()
        raise

    return {"message": "Platform deleted."}, 200


def export_platforms_csv():
    platforms = Platform.query.order_by(Platform.id).all()
    headers = ["name", "slug", "max_length", "hashtag_limit"]
    rows = [[p.name, p.slug, p.max_length, p.hashtag_limit] for p in platforms]
    return rows_to_csv_response("platforms-export.csv", headers, rows)


def export_platforms_pdf():
    platforms = Platform.query.order_by(Platform.id).all()
    headers = ["Name", "Slug", "Max Length", "Hashtag Limit", "Active"]
    rows = [
        [p.name, p.slug, p.max_length, p.hashtag_limit, p.is_active] for p in platforms
    ]
    return table_pdf_response("platforms-catalog.pdf", "Platform Catalog", headers, rows)


def import_platforms_csv(file):
    rows, header_errors = parse_csv_file(file, REQUIRED_IMPORT_COLUMNS)
    if header_errors:
        return {"errors": header_errors}, 400

    created = 0
    skipped = 0
    errors = []

    for i, row in enumerate(rows, start=2):
        payload = {
            "name": row.get("name", ""),
            "slug": row.get("slug", ""),
            "max_length": row.get("max_length", ""),
            "hashtag_limit": row.get("hashtag_limit", ""),
        }
        val_errors = _validate_platform_payload(payload)
        if val_errors:
            errors.append({"row": i, "message": "; ".join(val_errors)})
            continue

        if Platform.query.filter_by(slug=payload["slug"].strip().lower()).first():
            skipped += 1
            continue

        platform = Platform(
            name=payload["name"].strip(),
            slug=payload["slug"].strip().lower(),
            max_length=int(payload["max_length"]),
            hashtag_limit=int(payload["hashtag_limit"]),
        )
        db.session.add(platform)
        created += 1

    try:
        db.session.commit()
    except Exception:
        db.session.rollback()
        raise

    return {"created": created, "skipped": skipped, "errors": errors}, 200
