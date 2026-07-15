from functools import wraps

from flask import request
from flask_jwt_extended import current_user, verify_jwt_in_request, jwt_required

from app.config import Config


def roles_required(*roles):
    def decorator(fn):
        @wraps(fn)
        @jwt_required()
        def wrapper(*args, **kwargs):
            verify_jwt_in_request()
            if current_user is None:
                return {"error": "User not found."}, 401
            if not current_user.is_active:
                return {"error": "Account is deactivated."}, 403
            if current_user.role not in roles:
                return {"error": "Insufficient permissions."}, 403
            return fn(*args, **kwargs)

        return wrapper

    return decorator


def n8n_token_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        token = request.headers.get("X-N8N-TOKEN", "")
        if not Config.N8N_SHARED_SECRET or token != Config.N8N_SHARED_SECRET:
            return {"error": "Invalid n8n token."}, 401
        return fn(*args, **kwargs)

    return wrapper
