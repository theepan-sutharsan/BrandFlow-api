from werkzeug.security import check_password_hash, generate_password_hash

from app.extensions import db
from app.utils import utc_now


class User(db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    email = db.Column(db.String(255), unique=True, nullable=False)
    password = db.Column(db.String(255), nullable=False)
    role = db.Column(
        db.Enum("admin", "creator", name="user_role"),
        nullable=False,
        default="creator",
    )
    full_name = db.Column(db.String(255), nullable=False)
    bio = db.Column(db.Text, nullable=True)
    avatar_url = db.Column(db.String(500), nullable=True)
    preferred_language = db.Column(
        db.Enum("english", "tamil", "bilingual", name="user_preferred_language"),
        nullable=False,
        default="english",
    )
    is_active = db.Column(db.Boolean, nullable=False, default=True)
    created_at = db.Column(db.DateTime, nullable=False, default=utc_now)

    brand_profiles = db.relationship("BrandProfile", back_populates="user", lazy=True)
    campaigns = db.relationship("Campaign", back_populates="user", lazy=True)
    content_requests = db.relationship(
        "ContentRequest", back_populates="user", lazy=True
    )
    prompt_templates = db.relationship(
        "PromptTemplate", back_populates="user", lazy=True
    )

    def set_password(self, password):
        self.password = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password, password)

    def to_dict(self):
        return {
            "id": self.id,
            "email": self.email,
            "role": self.role,
            "full_name": self.full_name,
            "bio": self.bio,
            "avatar_url": self.avatar_url,
            "preferred_language": self.preferred_language,
            "is_active": self.is_active,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
