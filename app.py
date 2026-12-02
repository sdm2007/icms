from flask import Flask
from extensions import db, login_manager, csrf
from config import Config
from models import User, ROLE_LABELS


def create_app(config_class=Config):
    app = Flask(__name__)
    app.config.from_object(config_class)

    db.init_app(app)
    login_manager.init_app(app)
    csrf.init_app(app)

    @login_manager.user_loader
    def load_user(user_id):
        return User.query.get(int(user_id))

    # Register blueprints
    from blueprints.auth import bp as auth_bp
    from blueprints.dashboard import bp as dashboard_bp
    from blueprints.employees import bp as employees_bp
    from blueprints.attendance import bp as attendance_bp
    from blueprints.documents import bp as documents_bp
    from blueprints.facility import bp as facility_bp
    from blueprints.risk import bp as risk_bp
    from blueprints.sales import bp as sales_bp
    from blueprints.finance import bp as finance_bp
    from blueprints.projects import bp as projects_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(dashboard_bp)
    app.register_blueprint(employees_bp)
    app.register_blueprint(attendance_bp)
    app.register_blueprint(documents_bp)
    app.register_blueprint(facility_bp)
    app.register_blueprint(risk_bp)
    app.register_blueprint(sales_bp)
    app.register_blueprint(finance_bp)
    app.register_blueprint(projects_bp)

    @app.context_processor
    def inject_globals():
        return {"role_labels": ROLE_LABELS}

    @app.errorhandler(403)
    def forbidden(e):
        return ("<h1>403 - Forbidden</h1><p>You don't have permission to access "
                "this page.</p><a href='/'>Back to dashboard</a>"), 403

    @app.errorhandler(404)
    def not_found(e):
        return "<h1>404 - Not Found</h1><a href='/'>Back to dashboard</a>", 404

    with app.app_context():
        db.create_all()

    return app


app = create_app()

if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=5000)
