from app.extensions import db
from app.utils import utc_now


class PromptTemplate(db.Model):
    __tablename__ = "prompt_templates"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    name = db.Column(db.String(255), nullable=False)
    content_type = db.Column(
        db.Enum(
            "caption",
            "script",
            "ad_copy",
            "blog_post",
            "hashtags",
            name="prompt_template_content_type",
        ),
        nullable=False,
    )
    prompt_text = db.Column(db.Text, nullable=False)
    is_public = db.Column(db.Boolean, nullable=False, default=False)
    created_at = db.Column(db.DateTime, nullable=False, default=utc_now)

    user = db.relationship("User", back_populates="prompt_templates")

    def to_dict(self):
        return {
            "id": self.id,
            "user_id": self.user_id,
            "name": self.name,
            "content_type": self.content_type,
            "prompt_text": self.prompt_text,
            "is_public": self.is_public,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
