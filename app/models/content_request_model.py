from app.extensions import db
from app.utils import utc_now


class ContentRequest(db.Model):
    __tablename__ = "content_requests"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    campaign_id = db.Column(db.Integer, db.ForeignKey("campaigns.id"), nullable=True)
    brand_profile_id = db.Column(
        db.Integer, db.ForeignKey("brand_profiles.id"), nullable=True
    )
    topic = db.Column(db.String(500), nullable=False)
    content_type = db.Column(
        db.Enum(
            "caption",
            "script",
            "ad_copy",
            "blog_post",
            "hashtags",
            name="content_type",
        ),
        nullable=False,
    )
    language = db.Column(
        db.Enum("english", "tamil", "bilingual", name="content_language"),
        nullable=False,
    )
    source_text = db.Column(db.Text, nullable=True)
    status = db.Column(
        db.Enum("pending", "completed", "failed", name="content_request_status"),
        nullable=False,
        default="pending",
    )
    error_message = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, nullable=False, default=utc_now)

    user = db.relationship("User", back_populates="content_requests")
    campaign = db.relationship("Campaign", back_populates="content_requests")
    brand_profile = db.relationship("BrandProfile", back_populates="content_requests")
    content_items = db.relationship(
        "ContentItem",
        back_populates="content_request",
        lazy=True,
        cascade="all, delete-orphan",
    )

    def to_dict(self, include_items=False):
        data = {
            "id": self.id,
            "user_id": self.user_id,
            "campaign_id": self.campaign_id,
            "brand_profile_id": self.brand_profile_id,
            "topic": self.topic,
            "content_type": self.content_type,
            "language": self.language,
            "source_text": self.source_text,
            "status": self.status,
            "error_message": self.error_message,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
        if include_items:
            data["content_items"] = [item.to_dict() for item in self.content_items]
        return data
