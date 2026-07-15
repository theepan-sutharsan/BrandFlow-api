from flask_jwt_extended import create_access_token, current_user

from app.extensions import db
from app.models.user_model import User

VALID_LANGUAGES = {"english", "tamil", "bilingual"}
VALID_ROLES = {"admin", "creator"}


def _validate_register_payload(data):
    errors = []
    if not data.get("email"):
        errors.append("email is required.")
    if not data.get("password"):
        errors.append("password is required.")
    elif len(data["password"]) < 6:
        errors.append("password must be at least 6 characters.")
    if not data.get("full_name"):
        errors.append("full_name is required.")
    lang = data.get("preferred_language", "english")
    if lang not in VALID_LANGUAGES:
        errors.append(f"preferred_language must be one of: {', '.join(VALID_LANGUAGES)}.")
    role = data.get("role", "creator")
    if role not in VALID_ROLES:
        errors.append(f"role must be one of: {', '.join(VALID_ROLES)}.")
    return errors


def register(data):
    errors = _validate_register_payload(data)
    if errors:
        return {"errors": errors}, 400

    if User.query.filter_by(email=data["email"].strip().lower()).first():
        return {"error": "Email already registered."}, 409

    user = User(
        email=data["email"].strip().lower(),
        full_name=data["full_name"].strip(),
        preferred_language=data.get("preferred_language", "english"),
        role=data.get("role", "creator"),
    )
    user.set_password(data["password"])
    try:
        db.session.add(user)
        db.session.commit()
    except Exception:
        db.session.rollback()
        raise

    token = create_access_token(identity=str(user.id))
    return {
        "message": "Registration successful.",
        "access_token": token,
        "user": user.to_dict(),
    }, 201


def login(data):
    email = (data.get("email") or "").strip().lower()
    password = data.get("password") or ""

    if not email or not password:
        return {"errors": ["email and password are required."]}, 400

    user = User.query.filter_by(email=email).first()
    if not user or not user.check_password(password):
        return {"error": "Invalid email or password."}, 401

    if not user.is_active:
        return {"error": "Account is deactivated."}, 403

    token = create_access_token(identity=str(user.id))
    return {
        "message": "Login successful.",
        "access_token": token,
        "user": user.to_dict(),
    }, 200


def logout():
    return {"message": "Logged out successfully."}, 200


def get_profile():
    return {"user": current_user.to_dict()}, 200


def update_profile(data):
    errors = []
    if "preferred_language" in data and data["preferred_language"] not in VALID_LANGUAGES:
        errors.append(f"preferred_language must be one of: {', '.join(VALID_LANGUAGES)}.")
    if errors:
        return {"errors": errors}, 400

    if "full_name" in data:
        current_user.full_name = data["full_name"].strip()
    if "bio" in data:
        current_user.bio = data["bio"]
    if "avatar_url" in data:
        current_user.avatar_url = data["avatar_url"]
    if "preferred_language" in data:
        current_user.preferred_language = data["preferred_language"]

    try:
        db.session.commit()
    except Exception:
        db.session.rollback()
        raise

    return {"message": "Profile updated.", "user": current_user.to_dict()}, 200
