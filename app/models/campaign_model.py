from app.extensions import db
from app.utils import utc_now


class Campaign(db.Model):
    __tablename__ = "campaigns"
    __table_args__ = (
        db.UniqueConstraint("user_id", "name", name="uq_campaign_user_name"),
    )

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    name = db.Column(db.String(255), nullable=False)
    description = db.Column(db.Text, nullable=True)
    status = db.Column(
        db.Enum("active", "archived", name="campaign_status"),
        nullable=False,
        default="active",
    )
    created_at = db.Column(db.DateTime, nullable=False, default=utc_now)

    user = db.relationship("User", back_populates="campaigns")
    content_requests = db.relationship(
        "ContentRequest", back_populates="campaign", lazy=True
    )

    def to_dict(self):
        return {
            "id": self.id,
            "user_id": self.user_id,
            "name": self.name,
            "description": self.description,
            "status": self.status,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
