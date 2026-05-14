from flask import Flask, session, render_template, request, jsonify
from .config import Config
from .extensions import db, login_manager, csrf, migrate
from .utils.images import placeholder_menu_image, resolve_menu_image


def create_app():
    app = Flask(
        __name__,
        template_folder="../../frontend/templates",
        static_folder="../../frontend/static",
    )
    app.config.from_object(Config)

    db.init_app(app)
    login_manager.init_app(app)
    csrf.init_app(app)
    migrate.init_app(app, db)
    login_manager.login_view = "auth.login"

    from .models import User

    @login_manager.user_loader
    def load_user(user_id):
        return User.query.get(int(user_id))

    from .routes import (
        auth_routes,
        menu_routes,
        order_routes,
        reservation_routes,
        api_routes,
        admin_routes,
    )

    app.register_blueprint(auth_routes.bp)
    app.register_blueprint(menu_routes.bp)
    app.register_blueprint(order_routes.bp)
    app.register_blueprint(reservation_routes.bp)
    app.register_blueprint(api_routes.bp)
    app.register_blueprint(admin_routes.bp)

    @app.after_request
    def add_security_headers(response):
        if request.path.startswith("/static/images/") and response.status_code == 200:
            response.headers["Cache-Control"] = "public, max-age=2592000, immutable"
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["X-XSS-Protection"] = "1; mode=block"
        return response

    @app.errorhandler(404)
    def not_found(e):
        if request.path.startswith("/api/"):
            return jsonify({"error": "Not found"}), 404
        return render_template("errors/404.html"), 404

    @app.errorhandler(403)
    def forbidden(e):
        if request.path.startswith("/api/"):
            return jsonify({"error": "Forbidden"}), 403
        return render_template("errors/403.html"), 403

    @app.errorhandler(500)
    def server_error(e):
        if request.path.startswith("/api/"):
            return jsonify({"error": "Internal server error"}), 500
        return render_template("errors/500.html"), 500

    @app.route("/")
    def index():
        from .models import MenuItem
        from sqlalchemy.orm import selectinload

        featured_items = (
            MenuItem.query.options(selectinload(MenuItem.category))
            .filter(MenuItem.is_available.is_(True))
            .order_by(MenuItem.id.desc())
            .limit(4)
            .all()
        )
        return render_template("home.html", featured_items=featured_items)

    @app.context_processor
    def inject_image_helpers():
        def cart_quantity():
            cart = session.get("cart", {})
            try:
                return sum(int(quantity) for quantity in cart.values())
            except (TypeError, ValueError):
                return len(cart)

        return {
            "resolve_menu_image": resolve_menu_image,
            "placeholder_menu_image": placeholder_menu_image,
            "cart_quantity": cart_quantity,
        }

    return app
