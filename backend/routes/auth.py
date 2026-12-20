
from flask import Blueprint, request, jsonify
from flask_jwt_extended import (
    create_access_token,
    jwt_required,
    get_jwt_identity,
    verify_jwt_in_request
)
from sqlalchemy.exc import IntegrityError

from models import db, User, Base, AuditLog


auth_bp = Blueprint("auth", __name__)


# ==========================================
# GET CURRENT USER
# ==========================================

def get_current_user():

    identity = get_jwt_identity()

    if not identity:
        return None

    return db.session.get(User, int(identity))


# ==========================================
# REGISTER USER
# ==========================================

@auth_bp.route("/register", methods=["POST"])
def register():

    data = request.get_json(silent=True) or {}

    name = data.get("name")
    email = data.get("email")
    password = data.get("password")

    if not name or not email or not password:
        return jsonify({
            "status": "error",
            "message": "Name, email and password are required"
        }), 400

    name = str(name).strip()
    email = str(email).strip().lower()

    if len(password) < 8:
        return jsonify({
            "status": "error",
            "message": "Password must contain at least 8 characters"
        }), 400

    if not name or "@" not in email:
        return jsonify({
            "status": "error",
            "message": "Please provide a valid name and email"
        }), 400

    if User.query.filter_by(email=email).first():
        return jsonify({
            "status": "error",
            "message": "Email address is already registered"
        }), 409

    # First registered user becomes Admin.
    first_user = User.query.count() == 0

    if first_user:

        role = "Admin"
        base_id = None

    else:

        # All subsequent registrations require an Admin token.
        try:
            verify_jwt_in_request()
        except Exception:
            return jsonify({
                "status": "error",
                "message": "Only an administrator can register users"
            }), 401

        current_user = get_current_user()

        if not current_user or current_user.role != "Admin":
            return jsonify({
                "status": "error",
                "message": "Only an administrator can register users"
            }), 403

        role = data.get("role", "Logistics Officer")
        base_id = data.get("base_id")

        allowed_roles = [
            "Admin",
            "Base Commander",
            "Logistics Officer"
        ]

        if role not in allowed_roles:
            return jsonify({
                "status": "error",
                "message": "Invalid user role"
            }), 400

        if base_id is not None:
            try:
                base_id = int(base_id)
            except (ValueError, TypeError):
                return jsonify({
                    "status": "error",
                    "message": "Base ID must be a valid integer"
                }), 400

            if not db.session.get(Base, base_id):
                return jsonify({
                    "status": "error",
                    "message": "Selected base does not exist"
                }), 404

        if role != "Admin" and base_id is None:
            return jsonify({
                "status": "error",
                "message": "A base must be assigned to this user"
            }), 400

    try:

        user = User(
            name=name,
            email=email,
            role=role,
            base_id=base_id
        )

        user.set_password(password)

        db.session.add(user)
        db.session.flush()

        db.session.add(AuditLog(
            user_id=user.id,
            action="User Registered",
            entity_type="User",
            entity_id=user.id,
            details=f"New user registered with role {role}"
        ))

        db.session.commit()

        return jsonify({
            "status": "success",
            "message": "User registered successfully",
            "user": user.to_dict()
        }), 201

    except IntegrityError:

        db.session.rollback()

        return jsonify({
            "status": "error",
            "message": "Email address is already registered"
        }), 409

    except Exception:

        db.session.rollback()

        return jsonify({
            "status": "error",
            "message": "Unable to register user"
        }), 500


# ==========================================
# LOGIN USER
# ==========================================

@auth_bp.route("/login", methods=["POST"])
def login():

    data = request.get_json(silent=True) or {}

    email = data.get("email")
    password = data.get("password")

    if not email or not password:
        return jsonify({
            "status": "error",
            "message": "Email and password are required"
        }), 400

    email = str(email).strip().lower()

    user = User.query.filter_by(email=email).first()

    if not user or not user.check_password(password):
        return jsonify({
            "status": "error",
            "message": "Invalid email or password"
        }), 401

    access_token = create_access_token(
        identity=str(user.id)
    )

    return jsonify({
        "status": "success",
        "message": "Login successful",
        "access_token": access_token,
        "user": user.to_dict()
    }), 200


# ==========================================
# GET CURRENT LOGGED-IN USER
# ==========================================

@auth_bp.route("/me", methods=["GET"])
@jwt_required()
def get_me():

    user = get_current_user()

    if not user:
        return jsonify({
            "status": "error",
            "message": "User not found"
        }), 404

    return jsonify({
        "status": "success",
        "user": user.to_dict()
    }), 200
