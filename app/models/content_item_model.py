from app.extensions import db
from app.utils import utc_now


class ContentItem(db.Model):
    __tablename__ = "content_items"
    __table_args__ = (
        db.UniqueConstraint(
            "content_request_id",
            "platform_id",
            "version",
            name="uq_content_item_request_platform_version",
        ),
    )

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    content_request_id = db.Column(
        db.Integer, db.ForeignKey("content_requests.id"), nullable=False
    )
    platform_id = db.Column(db.Integer, db.ForeignKey("platforms.id"), nullable=False)
    body = db.Column(db.Text, nullable=False, default="")
    hashtags = db.Column(db.Text, nullable=True, default="")
    status = db.Column(
        db.Enum("draft", "approved", "rejected", name="content_item_status"),
        nullable=False,
        default="draft",
    )
    version = db.Column(db.Integer, nullable=False, default=1)
    created_at = db.Column(db.DateTime, nullable=False, default=utc_now)

    content_request = db.relationship("ContentRequest", back_populates="content_items")
    platform = db.relationship("Platform", back_populates="content_items")
    scheduled_post = db.relationship(
        "ScheduledPost",
        back_populates="content_item",
        uselist=False,
        cascade="all, delete-orphan",
    )

    def to_dict(self, include_platform=False, include_request=False):
        data = {
            "id": self.id,
            "content_request_id": self.content_request_id,
            "platform_id": self.platform_id,
            "body": self.body,
            "hashtags": self.hashtags,
            "status": self.status,
            "version": self.version,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
        if include_platform and self.platform:
            data["platform"] = self.platform.to_dict()
        if include_request and self.content_request:
            data["content_request"] = self.content_request.to_dict()
        return data
