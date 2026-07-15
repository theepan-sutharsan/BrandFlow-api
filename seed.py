"""Seed demo data for viva (section 19)."""

from datetime import timedelta

from dotenv import load_dotenv

load_dotenv()

from app import create_app
from app.extensions import db
from app.models.user_model import User
from app.models.platform_model import Platform
from app.models.brand_profile_model import BrandProfile
from app.models.campaign_model import Campaign
from app.models.content_request_model import ContentRequest
from app.models.content_item_model import ContentItem
from app.models.scheduled_post_model import ScheduledPost
from app.utils import utc_now


def seed():
    app = create_app()
    with app.app_context():
        if User.query.filter_by(email="admin@contentgen.test").first():
            print("Seed data already exists — skipping.")
            return

        admin = User(
            email="admin@contentgen.test",
            full_name="Admin User",
            role="admin",
            preferred_language="english",
        )
        admin.set_password("Admin123")

        priya = User(
            email="priya@contentgen.test",
            full_name="Priya Raman",
            role="creator",
            preferred_language="bilingual",
            bio="Handloom saree creator and boutique owner.",
        )
        priya.set_password("ChangeMe123")

        kevin = User(
            email="kevin@contentgen.test",
            full_name="Kevin Fernando",
            role="creator",
            preferred_language="english",
            bio="Tech tutorials and developer content.",
        )
        kevin.set_password("ChangeMe123")

        db.session.add_all([admin, priya, kevin])
        db.session.flush()

        platforms_data = [
            ("Instagram", "instagram", 2200, 30),
            ("YouTube", "youtube", 5000, 15),
            ("LinkedIn", "linkedin", 3000, 5),
            ("Facebook", "facebook", 63206, 30),
            ("Twitter/X", "twitter", 280, 3),
            ("TikTok", "tiktok", 2200, 30),
        ]
        platforms = {}
        for name, slug, max_len, hashtag_limit in platforms_data:
            p = Platform(
                name=name,
                slug=slug,
                max_length=max_len,
                hashtag_limit=hashtag_limit,
            )
            db.session.add(p)
            platforms[slug] = p
        db.session.flush()

        saree_profile = BrandProfile(
            user_id=priya.id,
            name="Saree Boutique",
            tone="casual",
            default_language="bilingual",
            description="Handloom saree store — warm festive voice",
            sample_text="Vanakkam makkale! Festive-ready silks are here…",
            is_default=True,
        )
        tech_profile = BrandProfile(
            user_id=kevin.id,
            name="Tech Channel",
            tone="professional",
            default_language="english",
            description="Developer tutorials channel",
            sample_text="In today's video we build a REST API from scratch.",
            is_default=True,
        )
        db.session.add_all([saree_profile, tech_profile])
        db.session.flush()

        diwali_campaign = Campaign(
            user_id=priya.id,
            name="Diwali 2026",
            description="Festive saree sale campaign",
            status="active",
        )
        db.session.add(diwali_campaign)
        db.session.flush()

        content_request = ContentRequest(
            user_id=priya.id,
            campaign_id=diwali_campaign.id,
            brand_profile_id=saree_profile.id,
            topic="Diwali sale — 30% off silk sarees",
            content_type="caption",
            language="bilingual",
            status="completed",
        )
        db.session.add(content_request)
        db.session.flush()

        instagram_item = ContentItem(
            content_request_id=content_request.id,
            platform_id=platforms["instagram"].id,
            body="[MOCK] Instagram: Diwali sale — 30% off silk sarees! Vanakkam makkale! "
            "Festive-ready Kanchipuram silks at unbeatable prices. Shop now!",
            hashtags="#DiwaliSale #SilkSarees #FestiveReady",
            status="approved",
            version=1,
        )
        facebook_item = ContentItem(
            content_request_id=content_request.id,
            platform_id=platforms["facebook"].id,
            body="[MOCK] Facebook: Diwali sale — 30% off silk sarees! Celebrate the festival "
            "with our handloom collection.",
            hashtags="#DiwaliSale #Handloom",
            status="draft",
            version=1,
        )
        linkedin_item = ContentItem(
            content_request_id=content_request.id,
            platform_id=platforms["linkedin"].id,
            body="[MOCK] LinkedIn: Diwali sale — 30% off silk sarees. Premium handloom silks "
            "for the discerning buyer.",
            hashtags="#DiwaliSale #LuxuryFashion",
            status="draft",
            version=1,
        )
        db.session.add_all([instagram_item, facebook_item, linkedin_item])
        db.session.flush()

        scheduled_post = ScheduledPost(
            content_item_id=instagram_item.id,
            scheduled_at=utc_now() + timedelta(hours=1),
            status="queued",
        )
        db.session.add(scheduled_post)

        db.session.commit()
        print("Seed data created successfully.")
        print("  Admin:   admin@contentgen.test / Admin123")
        print("  Priya:   priya@contentgen.test / ChangeMe123")
        print("  Kevin:   kevin@contentgen.test / ChangeMe123")


if __name__ == "__main__":
    seed()
