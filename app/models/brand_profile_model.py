from app.extensions import db
from app.utils import utc_now


class BrandProfile(db.Model):
    __tablename__ = "brand_profiles"
    __table_args__ = (
        db.UniqueConstraint("user_id", "name", name="uq_brand_profile_user_name"),
    )

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    name = db.Column(db.String(255), nullable=False)
    tone = db.Column(
        db.Enum(
            "professional",
            "casual",
            "humorous",
            "inspirational",
            "persuasive",
            name="brand_tone",
        ),
        nullable=False,
    )
    default_language = db.Column(
        db.Enum("english", "tamil", "bilingual", name="brand_default_language"),
        nullable=False,
        default="english",
    )
    description = db.Column(db.Text, nullable=True)
    sample_text = db.Column(db.Text, nullable=True)
    is_default = db.Column(db.Boolean, nullable=False, default=False)
    created_at = db.Column(db.DateTime, nullable=False, default=utc_now)

    user = db.relationship("User", back_populates="brand_profiles")
    content_requests = db.relationship(
        "ContentRequest", back_populates="brand_profile", lazy=True
    )

    def to_dict(self):
        return {
            "id": self.id,
            "user_id": self.user_id,
            "name": self.name,
            "tone": self.tone,
            "default_language": self.default_language,
            "description": self.description,
            "sample_text": self.sample_text,
            "is_default": self.is_default,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
