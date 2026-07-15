from flask_jwt_extended import current_user

from app.extensions import db
from app.models.brand_profile_model import BrandProfile
from app.models.campaign_model import Campaign
from app.models.content_request_model import ContentRequest
from app.models.content_item_model import ContentItem
from app.models.platform_model import Platform
from app.services import ai_service
from app.utils.csv_utils import parse_csv_file, rows_to_csv_response
from app.utils.pdf_utils import document_pdf_response

VALID_CONTENT_TYPES = {"caption", "script", "ad_copy", "blog_post", "hashtags"}
VALID_LANGUAGES = {"english", "tamil", "bilingual"}
VALID_STATUSES = {"pending", "completed", "failed"}


def _validate_content_request_payload(data):
    errors = []
    if not data.get("topic"):
        errors.append("topic is required.")
    if not data.get("content_type"):
        errors.append("content_type is required.")
    elif data["content_type"] not in VALID_CONTENT_TYPES:
        errors.append(f"content_type must be one of: {', '.join(VALID_CONTENT_TYPES)}.")
    if not data.get("language"):
        errors.append("language is required.")
    elif data["language"] not in VALID_LANGUAGES:
        errors.append(f"language must be one of: {', '.join(VALID_LANGUAGES)}.")
    return errors


def _resolve_platforms(platform_ids):
    if not platform_ids:
        return None, ["platform_ids is required and must not be empty."]
    platforms = Platform.query.filter(
        Platform.id.in_(platform_ids), Platform.is_active.is_(True)
    ).all()
    if len(platforms) != len(platform_ids):
        return None, ["One or more platform IDs are invalid or inactive."]
    return platforms, []


def _resolve_platforms_by_slugs(slug_str):
    slugs = [s.strip().lower() for s in slug_str.split(",") if s.strip()]
    if not slugs:
        return None, ["platforms must contain at least one slug."]
    platforms = Platform.query.filter(Platform.slug.in_(slugs)).all()
    found = {p.slug for p in platforms}
    missing = [s for s in slugs if s not in found]
    if missing:
        return None, [f"Unknown platform slugs: {', '.join(missing)}"]
    return platforms, []


def _can_access(request):
    if current_user.role == "admin":
        return True
    return request.user_id == current_user.id


def _create_items_from_variants(content_request, platforms, variants):
    slug_to_platform = {p.slug: p for p in platforms}
    items = []
    for variant in variants:
        slug = variant.get("platform_slug", "")
        platform = slug_to_platform.get(slug)
        if not platform:
            continue
        item = ContentItem(
            content_request_id=content_request.id,
            platform_id=platform.id,
            body=variant.get("body", ""),
            hashtags=variant.get("hashtags", ""),
            status="draft",
            version=1,
        )
        db.session.add(item)
        items.append(item)
    return items


def _run_generation(content_request, platforms):
    brand_profile = None
    if content_request.brand_profile_id:
        brand_profile = db.session.get(BrandProfile, content_request.brand_profile_id)

    try:
        variants = ai_service.generate_variants(
            topic=content_request.topic,
            content_type=content_request.content_type,
            language=content_request.language,
            brand_profile=brand_profile,
            platforms=platforms,
            source_text=content_request.source_text,
        )
    except Exception as exc:
        content_request.status = "failed"
        content_request.error_message = str(exc)
        db.session.commit()
        return None, {"error": "AI generation failed."}, 502

    items = _create_items_from_variants(content_request, platforms, variants)
    content_request.status = "completed"
    content_request.error_message = None
    return items, None, None


def generate_content(data):
    errors = _validate_content_request_payload(data)
    platform_ids = data.get("platform_ids", [])
    if not platform_ids:
        errors.append("platform_ids is required.")
    if errors:
        return {"errors": errors}, 400

    platforms, plat_errors = _resolve_platforms(platform_ids)
    if plat_errors:
        return {"errors": plat_errors}, 400

    if data.get("brand_profile_id"):
        bp = db.session.get(BrandProfile, data["brand_profile_id"])
        if not bp or bp.user_id != current_user.id:
            return {"error": "Brand profile not found."}, 404

    if data.get("campaign_id"):
        camp = db.session.get(Campaign, data["campaign_id"])
        if not camp or camp.user_id != current_user.id:
            return {"error": "Campaign not found."}, 404

    content_request = ContentRequest(
        user_id=current_user.id,
        campaign_id=data.get("campaign_id"),
        brand_profile_id=data.get("brand_profile_id"),
        topic=data["topic"].strip(),
        content_type=data["content_type"],
        language=data["language"],
        source_text=data.get("source_text"),
        status="pending",
    )
    try:
        db.session.add(content_request)
        db.session.flush()

        _, error_resp, status = _run_generation(content_request, platforms)
        if error_resp:
            return error_resp, status

        db.session.commit()
    except Exception:
        db.session.rollback()
        raise

    return {
        "message": "Content generated.",
        "content_request": content_request.to_dict(include_items=True),
    }, 201


def script_to_captions(data):
    source_text = data.get("source_text", "").strip()
    platform_ids = data.get("platform_ids", [])
    if not source_text:
        return {"errors": ["source_text is required."]}, 400
    if not platform_ids:
        return {"errors": ["platform_ids is required."]}, 400

    platforms, plat_errors = _resolve_platforms(platform_ids)
    if plat_errors:
        return {"errors": plat_errors}, 400

    content_request = ContentRequest(
        user_id=current_user.id,
        topic="Script to captions",
        content_type="caption",
        language=data.get("language", current_user.preferred_language),
        source_text=source_text,
        brand_profile_id=data.get("brand_profile_id"),
        campaign_id=data.get("campaign_id"),
        status="pending",
    )
    try:
        db.session.add(content_request)
        db.session.flush()

        _, error_resp, status = _run_generation(content_request, platforms)
        if error_resp:
            return error_resp, status

        db.session.commit()
    except Exception:
        db.session.rollback()
        raise

    return {
        "message": "Captions generated from script.",
        "content_request": content_request.to_dict(include_items=True),
    }, 201


def hashtag_tool(data):
    topic = (data.get("topic") or "").strip()
    platform_ids = data.get("platform_ids", [])
    if not topic:
        return {"errors": ["topic is required."]}, 400
    if not platform_ids:
        return {"errors": ["platform_ids is required."]}, 400

    platforms, plat_errors = _resolve_platforms(platform_ids)
    if plat_errors:
        return {"errors": plat_errors}, 400

    try:
        variants = ai_service.generate_hashtag_suggestions(topic, platforms)
    except Exception:
        return {"error": "AI generation failed."}, 502

    return {"suggestions": variants}, 200


def get_content_requests(campaign_id=None, content_type=None, status=None):
    query = ContentRequest.query
    if current_user.role != "admin":
        query = query.filter_by(user_id=current_user.id)
    if campaign_id:
        query = query.filter_by(campaign_id=campaign_id)
    if content_type:
        query = query.filter_by(content_type=content_type)
    if status:
        query = query.filter_by(status=status)
    requests = query.order_by(ContentRequest.created_at.desc()).all()
    return {"content_requests": [r.to_dict() for r in requests]}, 200


def get_content_request(request_id):
    content_request = db.session.get(ContentRequest, request_id)
    if not content_request:
        return {"error": "Content request not found."}, 404
    if not _can_access(content_request):
        return {"error": "Insufficient permissions."}, 403
    return {"content_request": content_request.to_dict(include_items=True)}, 200


def generate_pending_request(request_id):
    content_request = db.session.get(ContentRequest, request_id)
    if not content_request:
        return {"error": "Content request not found."}, 404
    if content_request.user_id != current_user.id:
        return {"error": "Insufficient permissions."}, 403
    if content_request.status != "pending":
        return {"error": "Only pending requests can be generated."}, 400

    existing_items = ContentItem.query.filter_by(content_request_id=request_id).all()
    if existing_items:
        platform_ids = list({i.platform_id for i in existing_items})
        platforms = Platform.query.filter(Platform.id.in_(platform_ids)).all()
        for item in existing_items:
            db.session.delete(item)
        db.session.flush()
    else:
        return {"error": "No platforms associated with this request."}, 400

    try:
        _, error_resp, status = _run_generation(content_request, platforms)
        if error_resp:
            return error_resp, status
        db.session.commit()
    except Exception:
        db.session.rollback()
        raise

    return {
        "message": "Content generated.",
        "content_request": content_request.to_dict(include_items=True),
    }, 200


def regenerate_request(request_id, data=None):
    data = data or {}
    content_request = db.session.get(ContentRequest, request_id)
    if not content_request:
        return {"error": "Content request not found."}, 404
    if content_request.user_id != current_user.id:
        return {"error": "Insufficient permissions."}, 403

    platform_ids = data.get("platform_ids")
    if platform_ids:
        platforms, plat_errors = _resolve_platforms(platform_ids)
        if plat_errors:
            return {"errors": plat_errors}, 400
    else:
        latest_items = (
            db.session.query(ContentItem)
            .filter_by(content_request_id=request_id)
            .order_by(ContentItem.platform_id, ContentItem.version.desc())
            .all()
        )
        seen = set()
        platform_ids = []
        for item in latest_items:
            if item.platform_id not in seen:
                seen.add(item.platform_id)
                platform_ids.append(item.platform_id)
        platforms = Platform.query.filter(Platform.id.in_(platform_ids)).all()

    brand_profile = None
    if content_request.brand_profile_id:
        brand_profile = db.session.get(BrandProfile, content_request.brand_profile_id)

    try:
        variants = ai_service.generate_variants(
            topic=content_request.topic,
            content_type=content_request.content_type,
            language=content_request.language,
            brand_profile=brand_profile,
            platforms=platforms,
            source_text=content_request.source_text,
        )
    except Exception:
        return {"error": "AI generation failed."}, 502

    slug_to_platform = {p.slug: p for p in platforms}
    new_items = []
    for variant in variants:
        slug = variant.get("platform_slug", "")
        platform = slug_to_platform.get(slug)
        if not platform:
            continue
        max_version = (
            db.session.query(db.func.max(ContentItem.version))
            .filter_by(content_request_id=request_id, platform_id=platform.id)
            .scalar()
            or 0
        )
        item = ContentItem(
            content_request_id=request_id,
            platform_id=platform.id,
            body=variant.get("body", ""),
            hashtags=variant.get("hashtags", ""),
            status="draft",
            version=max_version + 1,
        )
        db.session.add(item)
        new_items.append(item)

    try:
        db.session.commit()
    except Exception:
        db.session.rollback()
        raise

    return {
        "message": "Content regenerated.",
        "content_items": [i.to_dict(include_platform=True) for i in new_items],
    }, 201


def delete_content_request(request_id):
    content_request = db.session.get(ContentRequest, request_id)
    if not content_request:
        return {"error": "Content request not found."}, 404
    if not _can_access(content_request):
        return {"error": "Insufficient permissions."}, 403

    try:
        db.session.delete(content_request)
        db.session.commit()
    except Exception:
        db.session.rollback()
        raise

    return {"message": "Content request deleted."}, 200


def export_content_requests_csv():
    query = ContentRequest.query
    if current_user.role != "admin":
        query = query.filter_by(user_id=current_user.id)
    requests = query.order_by(ContentRequest.id).all()
    headers = [
        "id", "topic", "content_type", "language", "status", "campaign_id", "created_at"
    ]
    rows = [
        [
            r.id, r.topic, r.content_type, r.language, r.status,
            r.campaign_id or "", r.created_at,
        ]
        for r in requests
    ]
    return rows_to_csv_response("content-requests-export.csv", headers, rows)


def import_content_requests_csv(file):
    rows, header_errors = parse_csv_file(
        file, ["topic", "content_type", "platforms", "language"]
    )
    if header_errors:
        return {"errors": header_errors}, 400

    created = 0
    skipped = 0
    errors = []

    for i, row in enumerate(rows, start=2):
        payload = {
            "topic": row.get("topic", ""),
            "content_type": row.get("content_type", ""),
            "language": row.get("language", ""),
        }
        val_errors = _validate_content_request_payload(payload)
        platforms, plat_errors = _resolve_platforms_by_slugs(row.get("platforms", ""))
        if plat_errors:
            val_errors.extend(plat_errors)
        if val_errors:
            errors.append({"row": i, "message": "; ".join(val_errors)})
            continue

        content_request = ContentRequest(
            user_id=current_user.id,
            topic=payload["topic"].strip(),
            content_type=payload["content_type"],
            language=payload["language"],
            status="pending",
        )
        db.session.add(content_request)
        db.session.flush()

        for platform in platforms:
            placeholder = ContentItem(
                content_request_id=content_request.id,
                platform_id=platform.id,
                body="",
                hashtags="",
                status="draft",
                version=1,
            )
            db.session.add(placeholder)

        created += 1

    try:
        db.session.commit()
    except Exception:
        db.session.rollback()
        raise

    return {"created": created, "skipped": skipped, "errors": errors}, 200


def export_content_request_pdf(request_id):
    content_request = db.session.get(ContentRequest, request_id)
    if not content_request:
        return {"error": "Content request not found."}, 404
    if not _can_access(content_request):
        return {"error": "Insufficient permissions."}, 403

    sections = [
        (
            "Request Details",
            [
                ("Topic", content_request.topic),
                ("Content Type", content_request.content_type),
                ("Language", content_request.language),
                ("Status", content_request.status),
                ("Created", content_request.created_at.isoformat() if content_request.created_at else ""),
            ],
        )
    ]

    items = ContentItem.query.filter_by(content_request_id=request_id).all()
    for item in items:
        platform_name = item.platform.name if item.platform else "Unknown"
        sections.append(
            (
                f"Variant: {platform_name} (v{item.version})",
                [
                    ("Status", item.status),
                    ("Body", item.body),
                    ("Hashtags", item.hashtags or ""),
                ],
            )
        )

    return document_pdf_response(
        f"content-request-{request_id}.pdf",
        f"Content Request: {content_request.topic}",
        sections,
    )
