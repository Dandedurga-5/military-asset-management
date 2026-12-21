
import os

from flask import Flask, jsonify
from flask_cors import CORS
from flask_jwt_extended import JWTManager

from config import Config
from models import db, Base, AssetCategory


def create_app():

    app = Flask(__name__)

    # APPLICATION CONFIGURATION
    app.config.from_object(Config)

    # ALLOWED FRONTEND ORIGINS
    allowed_origins = [
        "http://localhost:5173",
        "http://127.0.0.1:5173"
    ]

    frontend_url = os.getenv("FRONTEND_URL")

    if frontend_url:
        allowed_origins.append(frontend_url.rstrip("/"))

    # ENABLE CORS
    CORS(
        app,
        resources={
            r"/api/*": {
                "origins": allowed_origins
            }
        }
    )

    # INITIALIZE DATABASE AND JWT
    db.init_app(app)
    jwt = JWTManager(app)

    # REGISTER BLUEPRINTS
    from routes.auth import auth_bp
    from routes.assets import assets_bp
    from routes.dashboard import dashboard_bp
    from routes.purchases import purchases_bp
    from routes.transfers import transfers_bp
    from routes.assignments import assignments_bp
    from routes.audit import audit_bp

    app.register_blueprint(auth_bp, url_prefix="/api/auth")
    app.register_blueprint(assets_bp, url_prefix="/api/assets")
    app.register_blueprint(dashboard_bp, url_prefix="/api/dashboard")
    app.register_blueprint(purchases_bp, url_prefix="/api/purchases")
    app.register_blueprint(transfers_bp, url_prefix="/api/transfers")
    app.register_blueprint(assignments_bp, url_prefix="/api/assignments")
    app.register_blueprint(audit_bp, url_prefix="/api/audit")

    # JWT ERROR HANDLERS
    @jwt.unauthorized_loader
    def missing_token(error):
        return jsonify({
            "status": "error",
            "message": "Authorization token is missing"
        }), 401

    @jwt.invalid_token_loader
    def invalid_token(error):
        return jsonify({
            "status": "error",
            "message": "Invalid authorization token"
        }), 422

    @jwt.expired_token_loader
    def expired_token(jwt_header, jwt_payload):
        return jsonify({
            "status": "error",
            "message": "Your login session has expired. Please log in again."
        }), 401

    # HEALTH CHECK
    @app.route("/api/health", methods=["GET"])
    def health_check():
        return jsonify({
            "status": "success",
            "message": "Military Asset Management API is running"
        }), 200

    # CREATE DATABASE TABLES AND INITIAL DATA
    with app.app_context():

        db.create_all()

        if Base.query.count() == 0:
            sample_bases = [
                Base(name="North Base", location="North Region"),
                Base(name="South Base", location="South Region"),
                Base(name="Central Base", location="Central Region")
            ]
            db.session.add_all(sample_bases)

        if AssetCategory.query.count() == 0:
            sample_categories = [
                AssetCategory(
                    name="Vehicles",
                    description="General transport vehicles"
                ),
                AssetCategory(
                    name="Equipment",
                    description="General support equipment"
                ),
                AssetCategory(
                    name="Communication",
                    description="General communication equipment"
                ),
                AssetCategory(
                    name="Supplies",
                    description="General inventory supplies"
                )
            ]
            db.session.add_all(sample_categories)

        db.session.commit()

    return app


app = create_app()


if __name__ == "__main__":
    app.run(
        host="127.0.0.1",
        port=5000,
        debug=True
    )