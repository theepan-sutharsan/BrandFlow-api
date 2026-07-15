from flask_jwt_extended import current_user

from app.extensions import db
from app.models.user_model import User
from app.utils.csv_utils import parse_csv_file, rows_to_csv_response

VALID_LANGUAGES = {"english", "tamil", "bilingual"}
VALID_ROLES = {"admin", "creator"}


def _validate_user_payload(data, user_id=None):
    errors = []
    if not data.get("email"):
        errors.append("email is required.")
    if not data.get("full_name"):
        errors.append("full_name is required.")
    if "preferred_language" in data and data["preferred_language"] not in VALID_LANGUAGES:
        errors.append(f"preferred_language must be one of: {', '.join(VALID_LANGUAGES)}.")
    if "role" in data and data["role"] not in VALID_ROLES:
        errors.append(f"role must be one of: {', '.join(VALID_ROLES)}.")
    if data.get("email"):
        existing = User.query.filter_by(email=data["email"].strip().lower()).first()
        if existing and existing.id != user_id:
            errors.append("email already exists.")
    return errors


def _can_access_user(user, target):
    if current_user.role == "admin":
        return True
    return current_user.id == target.id


def get_users(q=None, role=None, status=None):
    query = User.query
    if q:
        like = f"%{q}%"
        query = query.filter(
            db.or_(User.email.ilike(like), User.full_name.ilike(like))
        )
    if role:
        query = query.filter_by(role=role)
    if status is not None:
        is_active = status.lower() in ("true", "1", "active")
        query = query.filter_by(is_active=is_active)
    users = query.order_by(User.created_at.desc()).all()
    return {"users": [u.to_dict() for u in users]}, 200


def get_user(user_id):
    user = db.session.get(User, user_id)
    if not user:
        return {"error": "User not found."}, 404
    if not _can_access_user(current_user, user):
        return {"error": "Insufficient permissions."}, 403
    return {"user": user.to_dict()}, 200


def update_user(user_id, data):
    user = db.session.get(User, user_id)
    if not user:
        return {"error": "User not found."}, 404
    if not _can_access_user(current_user, user):
        return {"error": "Insufficient permissions."}, 403

    errors = _validate_user_payload(data, user_id)
    if errors:
        return {"errors": errors}, 400

    if "email" in data:
        user.email = data["email"].strip().lower()
    if "full_name" in data:
        user.full_name = data["full_name"].strip()
    if "bio" in data:
        user.bio = data["bio"]
    if "avatar_url" in data:
        user.avatar_url = data["avatar_url"]
    if "preferred_language" in data:
        user.preferred_language = data["preferred_language"]
    if current_user.role == "admin" and "role" in data:
        user.role = data["role"]

    try:
        db.session.commit()
    except Exception:
        db.session.rollback()
        raise

    return {"message": "User updated.", "user": user.to_dict()}, 200


def patch_user_status(user_id, data):
    user = db.session.get(User, user_id)
    if not user:
        return {"error": "User not found."}, 404

    if "is_active" not in data:
        return {"errors": ["is_active is required."]}, 400

    user.is_active = bool(data["is_active"])
    try:
        db.session.commit()
    except Exception:
        db.session.rollback()
        raise

    return {"message": "User status updated.", "user": user.to_dict()}, 200


def delete_user(user_id):
    user = db.session.get(User, user_id)
    if not user:
        return {"error": "User not found."}, 404

    try:
        db.session.delete(user)
        db.session.commit()
    except Exception:
        db.session.rollback()
        raise

    return {"message": "User deleted."}, 200


def export_users_csv():
    users = User.query.order_by(User.id).all()
    headers = ["email", "full_name", "preferred_language", "role", "is_active", "created_at"]
    rows = [
        [u.email, u.full_name, u.preferred_language, u.role, u.is_active, u.created_at]
        for u in users
    ]
    return rows_to_csv_response("users-export.csv", headers, rows)


def import_users_csv(file):
    rows, header_errors = parse_csv_file(
        file, ["email", "full_name", "preferred_language", "password"]
    )
    if header_errors:
        return {"errors": header_errors}, 400

    created = 0
    skipped = 0
    errors = []

    for i, row in enumerate(rows, start=2):
        payload = {
            "email": row.get("email", ""),
            "full_name": row.get("full_name", ""),
            "preferred_language": row.get("preferred_language", "english"),
        }
        val_errors = _validate_user_payload({**payload, "password": row.get("password", "")})
        if not row.get("password"):
            val_errors.append("password is required.")
        if val_errors:
            errors.append({"row": i, "message": "; ".join(val_errors)})
            continue

        if User.query.filter_by(email=payload["email"].strip().lower()).first():
            skipped += 1
            continue

        user = User(
            email=payload["email"].strip().lower(),
            full_name=payload["full_name"].strip(),
            preferred_language=payload.get("preferred_language", "english"),
            role="creator",
        )
        user.set_password(row["password"])
        db.session.add(user)
        created += 1

    try:
        db.session.commit()
    except Exception:
        db.session.rollback()
        raise

    return {"created": created, "skipped": skipped, "errors": errors}, 200
