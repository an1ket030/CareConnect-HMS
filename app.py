import os
from flask import Flask, render_template
from config import Config
from extensions import db, login_manager, migrate
from models import User, Role
from werkzeug.security import generate_password_hash

def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)

    import json
    app.jinja_env.filters['loads'] = lambda s: json.loads(s) if s else {}

    import datetime
    @app.context_processor
    def inject_now():
        return {"now": datetime.datetime.now}

    # ensure instance dir exists
    os.makedirs(os.path.join(app.root_path, "instance"), exist_ok=True)

    db.init_app(app)
    migrate.init_app(app, db)
    login_manager.init_app(app)
    login_manager.login_view = "auth.login"

    from routes.auth_routes import auth_bp
    from routes.admin_routes import admin_bp
    from routes.doctor_routes import doctor_bp
    from routes.patient_routes import patient_bp
    from routes.api_routes import api_bp

    app.register_blueprint(auth_bp, url_prefix="/auth")
    app.register_blueprint(admin_bp, url_prefix="/admin")
    app.register_blueprint(doctor_bp, url_prefix="/doctor")
    app.register_blueprint(patient_bp, url_prefix="/patient")
    app.register_blueprint(api_bp, url_prefix="/api")

    @login_manager.user_loader
    def load_user(user_id):
        return User.query.get(int(user_id))

    @app.errorhandler(403)
    def forbidden(e):
        return render_template("errors/403.html"), 403

    @app.errorhandler(404)
    def not_found(e):
        return render_template("errors/404.html"), 404

    @app.route("/")
    def index():
        return render_template("index.html")

    with app.app_context():
        from models import db as _db
        _db.create_all()

        # Seed default admin if not exists
        admin_email = "admin@hospital.local"
        if not User.query.filter_by(email=admin_email).first():
            admin = User(
                username="Admin",
                email=admin_email,
                role=Role.ADMIN
            )
            admin.password_hash = generate_password_hash("admin123")
            db.session.add(admin)
            db.session.commit()
            print("Default admin created -> email: admin@hospital.local, password: admin123")

    return app

if __name__ == "__main__":
    app = create_app()
    app.run(debug=True)
