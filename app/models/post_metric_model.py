from app.extensions import db
from app.utils import utc_now


class PostMetric(db.Model):
    __tablename__ = "post_metrics"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    scheduled_post_id = db.Column(
        db.Integer, db.ForeignKey("scheduled_posts.id"), nullable=False
    )
    likes = db.Column(db.Integer, nullable=False, default=0)
    comments = db.Column(db.Integer, nullable=False, default=0)
    shares = db.Column(db.Integer, nullable=False, default=0)
    views = db.Column(db.Integer, nullable=False, default=0)
    fetched_at = db.Column(db.DateTime, nullable=False, default=utc_now)
    created_at = db.Column(db.DateTime, nullable=False, default=utc_now)

    scheduled_post = db.relationship("ScheduledPost", back_populates="metrics")

    def to_dict(self):
        return {
            "id": self.id,
            "scheduled_post_id": self.scheduled_post_id,
            "likes": self.likes,
            "comments": self.comments,
            "shares": self.shares,
            "views": self.views,
            "fetched_at": self.fetched_at.isoformat() if self.fetched_at else None,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
