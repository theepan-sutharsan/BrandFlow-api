from app.extensions import db
from app.utils import utc_now


class ScheduledPost(db.Model):
    __tablename__ = "scheduled_posts"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    content_item_id = db.Column(
        db.Integer,
        db.ForeignKey("content_items.id"),
        unique=True,
        nullable=False,
    )
    scheduled_at = db.Column(db.DateTime, nullable=False)
    status = db.Column(
        db.Enum(
            "queued",
            "dispatched",
            "published",
            "failed",
            "cancelled",
            name="scheduled_post_status",
        ),
        nullable=False,
        default="queued",
    )
    n8n_execution_id = db.Column(db.String(255), nullable=True)
    published_url = db.Column(db.String(500), nullable=True)
    error_message = db.Column(db.Text, nullable=True)
    published_at = db.Column(db.DateTime, nullable=True)
    created_at = db.Column(db.DateTime, nullable=False, default=utc_now)

    content_item = db.relationship("ContentItem", back_populates="scheduled_post")
    metrics = db.relationship(
        "PostMetric", back_populates="scheduled_post", lazy=True, cascade="all, delete-orphan"
    )

    def to_dict(self, include_item=False):
        data = {
            "id": self.id,
            "content_item_id": self.content_item_id,
            "scheduled_at": self.scheduled_at.isoformat() if self.scheduled_at else None,
            "status": self.status,
            "n8n_execution_id": self.n8n_execution_id,
            "published_url": self.published_url,
            "error_message": self.error_message,
            "published_at": self.published_at.isoformat() if self.published_at else None,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
        if include_item and self.content_item:
            data["content_item"] = self.content_item.to_dict(
                include_platform=True, include_request=True
            )
        return data
