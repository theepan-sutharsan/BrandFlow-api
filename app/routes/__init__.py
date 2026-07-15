def register_blueprints(app):
    from app.routes.auth_routes import auth_bp
    from app.routes.user_routes import users_bp
    from app.routes.platform_routes import platforms_bp
    from app.routes.brand_profile_routes import brand_profiles_bp
    from app.routes.campaign_routes import campaigns_bp
    from app.routes.content_request_routes import content_requests_bp
    from app.routes.generate_routes import generate_bp
    from app.routes.tools_routes import tools_bp
    from app.routes.content_item_routes import content_items_bp
    from app.routes.scheduled_post_routes import scheduled_posts_bp
    from app.routes.n8n_routes import n8n_bp
    from app.routes.prompt_template_routes import prompt_templates_bp
    from app.routes.dashboard_routes import dashboard_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(users_bp)
    app.register_blueprint(platforms_bp)
    app.register_blueprint(brand_profiles_bp)
    app.register_blueprint(campaigns_bp)
    app.register_blueprint(content_requests_bp)
    app.register_blueprint(generate_bp)
    app.register_blueprint(tools_bp)
    app.register_blueprint(content_items_bp)
    app.register_blueprint(scheduled_posts_bp)
    app.register_blueprint(n8n_bp)
    app.register_blueprint(prompt_templates_bp)
    app.register_blueprint(dashboard_bp)
