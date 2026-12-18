"""High-Value Sales Aggregator Flask application factory."""
import os
import secrets
from datetime import datetime
from pathlib import Path

from flask import Flask, abort, render_template, request, session
from flask_login import LoginManager

from config import Config
from models.db import init_app as init_database
from models.user import User


login_manager = LoginManager()
login_manager.login_view = "auth.login"
login_manager.login_message = "Please log in to access your sales workspace."
login_manager.login_message_category = "info"


@login_manager.user_loader
def load_user(user_id):
    return User.load_user(user_id)


def create_app(test_config=None):
    app = Flask(__name__)
    app.config.from_object(Config)
    if test_config:
        app.config.update(test_config)

    database_path = Path(app.config["DATABASE"])
    if str(database_path) != ":memory:":
        database_path.parent.mkdir(parents=True, exist_ok=True)

    init_database(app)
    login_manager.init_app(app)

    from routes.auth import bp as auth_bp
    from routes.dashboard import bp as dashboard_bp
    from routes.sales import bp as sales_bp
    from routes.analytics import bp as analytics_bp
    from routes.reports import bp as reports_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(dashboard_bp)
    app.register_blueprint(sales_bp)
    app.register_blueprint(analytics_bp)
    app.register_blueprint(reports_bp)

    @app.before_request
    def csrf_protect():
        """Require a session-bound token on every state-changing form POST."""
        if request.method != "POST" or not app.config.get("CSRF_ENABLED", True):
            return None
        expected = session.get("_csrf_token", "")
        supplied = request.form.get("_csrf_token", "")
        if not expected or not supplied or not secrets.compare_digest(expected, supplied):
            abort(400)
        return None

    if app.config.get("SEED_DEMO_DATA"):
        from services.seed_data import seed_initial_data
        with app.app_context():
            seed_initial_data()

    @app.route("/")
    def index():
        return render_template("index.html")

    @app.context_processor
    def inject_globals():
        if "_csrf_token" not in session:
            session["_csrf_token"] = secrets.token_urlsafe(32)
        return {
            "currency": app.config.get("CURRENCY", "₹"),
            "current_year": datetime.now().year,
            "now": datetime.now(),
            "csrf_token": session["_csrf_token"],
        }

    def indian_number(value, decimals=2):
        """Format numbers with Indian digit grouping (for example 8,53,671)."""
        try:
            number = float(value or 0)
        except (TypeError, ValueError):
            number = 0
        sign = "-" if number < 0 else ""
        fixed = f"{abs(number):,.{decimals}f}"
        whole, dot, fraction = fixed.partition(".")
        whole = whole.replace(",", "")
        if len(whole) > 3:
            tail = whole[-3:]
            head = whole[:-3]
            groups = []
            while head:
                groups.insert(0, head[-2:])
                head = head[:-2]
            whole = ",".join(groups + [tail])
        return sign + whole + (dot + fraction if dot else "")

    @app.template_filter("money")
    def money(value):
        return f"{app.config.get('CURRENCY', '₹')}{indian_number(value, 2)}"

    @app.template_filter("integer")
    def integer(value):
        try:
            return indian_number(int(value or 0), 0)
        except (TypeError, ValueError):
            return "0"

    @app.errorhandler(400)
    def bad_request(_error):
        return render_template(
            "error.html", code=400,
            message="Your form session is invalid or expired. Please go back and try again.",
        ), 400

    @app.errorhandler(404)
    def not_found(_error):
        return render_template("error.html", code=404, message="The page you requested could not be found."), 404

    @app.errorhandler(500)
    def server_error(_error):
        return render_template("error.html", code=500, message="Something went wrong. Please try again."), 500

    return app


app = create_app()


if __name__ == "__main__":
    app.run(
        host="0.0.0.0",
        port=int(os.environ.get("PORT", "5000")),
        debug=False,
        threaded=True,
    )
