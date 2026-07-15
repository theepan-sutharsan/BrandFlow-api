from flask_jwt_extended import current_user

from app.extensions import db
from app.models.brand_profile_model import BrandProfile
from app.utils.csv_utils import parse_csv_file, rows_to_csv_response

VALID_TONES = {"professional", "casual", "humorous", "inspirational", "persuasive"}
VALID_LANGUAGES = {"english", "tamil", "bilingual"}


def _validate_brand_profile_payload(data, user_id, profile_id=None):
    errors = []
    if not data.get("name"):
        errors.append("name is required.")
    if not data.get("tone"):
        errors.append("tone is required.")
    elif data["tone"] not in VALID_TONES:
        errors.append(f"tone must be one of: {', '.join(VALID_TONES)}.")
    if data.get("default_language") and data["default_language"] not in VALID_LANGUAGES:
        errors.append(f"default_language must be one of: {', '.join(VALID_LANGUAGES)}.")

    if data.get("name"):
        existing = BrandProfile.query.filter_by(
            user_id=user_id, name=data["name"].strip()
        ).first()
        if existing and existing.id != profile_id:
            errors.append("name already exists for this user.")

    return errors


def _can_access(profile):
    if current_user.role == "admin":
        return True
    return profile.user_id == current_user.id


def get_brand_profiles():
    if current_user.role == "admin":
        profiles = BrandProfile.query.order_by(BrandProfile.created_at.desc()).all()
    else:
        profiles = (
            BrandProfile.query.filter_by(user_id=current_user.id)
            .order_by(BrandProfile.created_at.desc())
            .all()
        )
    return {"brand_profiles": [p.to_dict() for p in profiles]}, 200


def get_brand_profile(profile_id):
    profile = db.session.get(BrandProfile, profile_id)
    if not profile:
        return {"error": "Brand profile not found."}, 404
    if not _can_access(profile):
        return {"error": "Insufficient permissions."}, 403
    return {"brand_profile": profile.to_dict()}, 200


def create_brand_profile(data):
    errors = _validate_brand_profile_payload(data, current_user.id)
    if errors:
        return {"errors": errors}, 400

    is_default = bool(data.get("is_default", False))
    if is_default:
        BrandProfile.query.filter_by(user_id=current_user.id, is_default=True).update(
            {"is_default": False}
        )

    profile = BrandProfile(
        user_id=current_user.id,
        name=data["name"].strip(),
        tone=data["tone"],
        default_language=data.get("default_language", "english"),
        description=data.get("description"),
        sample_text=data.get("sample_text"),
        is_default=is_default,
    )
    try:
        db.session.add(profile)
        db.session.commit()
    except Exception:
        db.session.rollback()
        raise

    return {"message": "Brand profile created.", "brand_profile": profile.to_dict()}, 201


def update_brand_profile(profile_id, data):
    profile = db.session.get(BrandProfile, profile_id)
    if not profile:
        return {"error": "Brand profile not found."}, 404
    if profile.user_id != current_user.id:
        return {"error": "Insufficient permissions."}, 403

    errors = _validate_brand_profile_payload(data, current_user.id, profile_id)
    if errors:
        return {"errors": errors}, 400

    if "name" in data:
        profile.name = data["name"].strip()
    if "tone" in data:
        profile.tone = data["tone"]
    if "default_language" in data:
        profile.default_language = data["default_language"]
    if "description" in data:
        profile.description = data["description"]
    if "sample_text" in data:
        profile.sample_text = data["sample_text"]
    if "is_default" in data and data["is_default"]:
        BrandProfile.query.filter_by(user_id=current_user.id, is_default=True).update(
            {"is_default": False}
        )
        profile.is_default = True

    try:
        db.session.commit()
    except Exception:
        db.session.rollback()
        raise

    return {"message": "Brand profile updated.", "brand_profile": profile.to_dict()}, 200


def set_default_brand_profile(profile_id):
    profile = db.session.get(BrandProfile, profile_id)
    if not profile:
        return {"error": "Brand profile not found."}, 404
    if profile.user_id != current_user.id:
        return {"error": "Insufficient permissions."}, 403

    BrandProfile.query.filter_by(user_id=current_user.id, is_default=True).update(
        {"is_default": False}
    )
    profile.is_default = True
    try:
        db.session.commit()
    except Exception:
        db.session.rollback()
        raise

    return {"message": "Default brand profile set.", "brand_profile": profile.to_dict()}, 200


def delete_brand_profile(profile_id):
    profile = db.session.get(BrandProfile, profile_id)
    if not profile:
        return {"error": "Brand profile not found."}, 404
    if not _can_access(profile):
        return {"error": "Insufficient permissions."}, 403

    try:
        db.session.delete(profile)
        db.session.commit()
    except Exception:
        db.session.rollback()
        raise

    return {"message": "Brand profile deleted."}, 200


def export_brand_profiles_csv():
    profiles = (
        BrandProfile.query.filter_by(user_id=current_user.id)
        .order_by(BrandProfile.id)
        .all()
    )
    headers = ["name", "tone", "default_language", "description", "sample_text"]
    rows = [
        [p.name, p.tone, p.default_language, p.description or "", p.sample_text or ""]
        for p in profiles
    ]
    return rows_to_csv_response("brand-profiles-export.csv", headers, rows)


def import_brand_profiles_csv(file):
    rows, header_errors = parse_csv_file(
        file, ["name", "tone", "default_language", "description", "sample_text"]
    )
    if header_errors:
        return {"errors": header_errors}, 400

    created = 0
    skipped = 0
    errors = []

    for i, row in enumerate(rows, start=2):
        payload = {
            "name": row.get("name", ""),
            "tone": row.get("tone", ""),
            "default_language": row.get("default_language", "english"),
            "description": row.get("description", ""),
            "sample_text": row.get("sample_text", ""),
        }
        val_errors = _validate_brand_profile_payload(payload, current_user.id)
        if val_errors:
            errors.append({"row": i, "message": "; ".join(val_errors)})
            continue

        if BrandProfile.query.filter_by(
            user_id=current_user.id, name=payload["name"].strip()
        ).first():
            skipped += 1
            continue

        profile = BrandProfile(
            user_id=current_user.id,
            name=payload["name"].strip(),
            tone=payload["tone"],
            default_language=payload.get("default_language", "english"),
            description=payload.get("description"),
            sample_text=payload.get("sample_text"),
        )
        db.session.add(profile)
        created += 1

    try:
        db.session.commit()
    except Exception:
        db.session.rollback()
        raise

    return {"created": created, "skipped": skipped, "errors": errors}, 200
