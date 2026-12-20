
from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from sqlalchemy.exc import IntegrityError

from models import db, Asset, AssetCategory, Base, User, AuditLog

assets_bp = Blueprint("assets", __name__)


def get_current_user():
    return db.session.get(User, int(get_jwt_identity()))


def asset_to_dict(asset):
    return {
        "id": asset.id,
        "name": asset.name,
        "category_id": asset.category_id,
        "category": asset.category.name,
        "base_id": asset.base_id,
        "base": asset.base.name,
        "quantity": asset.quantity,
        "unit": asset.unit,
        "created_at": (
            asset.created_at.isoformat()
            if asset.created_at else None
        )
    }


def add_audit_log(user, action, asset, details):
    db.session.add(AuditLog(
        user_id=user.id,
        action=action,
        entity_type="Asset",
        entity_id=asset.id,
        details=details
    ))


# ==========================================
# GET ALL ASSETS
# ==========================================

@assets_bp.route("/", methods=["GET"])
@jwt_required()
def get_assets():

    user = get_current_user()

    if not user:
        return jsonify({"message": "User not found"}), 404

    query = Asset.query

    if user.role != "Admin":
        query = query.filter_by(base_id=user.base_id)

    assets = query.order_by(Asset.id.desc()).all()

    return jsonify({
        "status": "success",
        "assets": [asset_to_dict(asset) for asset in assets]
    }), 200


# ==========================================
# GET SINGLE ASSET
# ==========================================

@assets_bp.route("/<int:asset_id>", methods=["GET"])
@jwt_required()
def get_asset(asset_id):

    user = get_current_user()

    if not user:
        return jsonify({"message": "User not found"}), 404

    asset = db.session.get(Asset, asset_id)

    if not asset:
        return jsonify({"message": "Asset not found"}), 404

    if user.role != "Admin" and asset.base_id != user.base_id:
        return jsonify({"message": "Access denied"}), 403

    return jsonify({
        "status": "success",
        "asset": asset_to_dict(asset)
    }), 200


# ==========================================
# ADD ASSET
# ==========================================

@assets_bp.route("/", methods=["POST"])
@jwt_required()
def add_asset():

    user = get_current_user()

    if not user:
        return jsonify({"message": "User not found"}), 404

    if user.role not in ["Admin", "Logistics Officer"]:
        return jsonify({"message": "Permission denied"}), 403

    data = request.get_json(silent=True) or {}

    name = data.get("name")
    category_id = data.get("category_id")
    quantity = data.get("quantity")
    unit = data.get("unit", "Units")

    if not name or category_id is None or quantity is None:
        return jsonify({
            "message": "Name, category_id and quantity are required"
        }), 400

    if not isinstance(name, str) or not name.strip():
        return jsonify({"message": "Invalid asset name"}), 400

    if not isinstance(unit, str) or not unit.strip():
        return jsonify({"message": "Invalid unit"}), 400

    try:
        category_id = int(category_id)
        quantity = int(quantity)
    except (ValueError, TypeError):
        return jsonify({"message": "Invalid numeric values"}), 400

    if quantity < 0:
        return jsonify({"message": "Quantity cannot be negative"}), 400

    if user.role == "Admin":
        if data.get("base_id") is None:
            return jsonify({"message": "base_id is required"}), 400

        try:
            base_id = int(data["base_id"])
        except (ValueError, TypeError):
            return jsonify({"message": "Invalid base_id"}), 400
    else:
        base_id = user.base_id

    if base_id is None:
        return jsonify({"message": "User has no assigned base"}), 400

    category = db.session.get(AssetCategory, category_id)
    base = db.session.get(Base, base_id)

    if not category:
        return jsonify({"message": "Category not found"}), 404

    if not base:
        return jsonify({"message": "Base not found"}), 404

    asset = Asset(
        name=name.strip(),
        category_id=category_id,
        base_id=base_id,
        quantity=quantity,
        unit=unit.strip()
    )

    try:
        db.session.add(asset)
        db.session.flush()

        add_audit_log(
            user,
            "Asset Created",
            asset,
            f"Created {asset.name}, quantity: {quantity}"
        )

        db.session.commit()

    except IntegrityError:
        db.session.rollback()
        return jsonify({
            "message": "This asset already exists at this base"
        }), 409

    return jsonify({
        "status": "success",
        "message": "Asset added successfully",
        "asset": asset_to_dict(asset)
    }), 201


# ==========================================
# UPDATE ASSET
# ==========================================

@assets_bp.route("/<int:asset_id>", methods=["PUT"])
@jwt_required()
def update_asset(asset_id):

    user = get_current_user()

    if not user:
        return jsonify({"message": "User not found"}), 404

    if user.role not in ["Admin", "Logistics Officer"]:
        return jsonify({"message": "Permission denied"}), 403

    asset = db.session.get(Asset, asset_id)

    if not asset:
        return jsonify({"message": "Asset not found"}), 404

    if user.role != "Admin" and asset.base_id != user.base_id:
        return jsonify({"message": "Access denied"}), 403

    data = request.get_json(silent=True) or {}

    if "name" in data:
        if not isinstance(data["name"], str) or not data["name"].strip():
            return jsonify({"message": "Invalid name"}), 400
        asset.name = data["name"].strip()

    if "quantity" in data:
        try:
            quantity = int(data["quantity"])
        except (ValueError, TypeError):
            return jsonify({"message": "Invalid quantity"}), 400

        if quantity < 0:
            return jsonify({"message": "Quantity cannot be negative"}), 400

        asset.quantity = quantity

    if "unit" in data:
        if not isinstance(data["unit"], str) or not data["unit"].strip():
            return jsonify({"message": "Invalid unit"}), 400
        asset.unit = data["unit"].strip()

    if "category_id" in data:
        try:
            category_id = int(data["category_id"])
        except (ValueError, TypeError):
            return jsonify({"message": "Invalid category_id"}), 400

        if not db.session.get(AssetCategory, category_id):
            return jsonify({"message": "Category not found"}), 404

        asset.category_id = category_id

    if user.role == "Admin" and "base_id" in data:
        try:
            base_id = int(data["base_id"])
        except (ValueError, TypeError):
            return jsonify({"message": "Invalid base_id"}), 400

        if not db.session.get(Base, base_id):
            return jsonify({"message": "Base not found"}), 404

        asset.base_id = base_id

    try:
        add_audit_log(
            user,
            "Asset Updated",
            asset,
            f"Updated asset {asset.name}"
        )

        db.session.commit()

    except IntegrityError:
        db.session.rollback()
        return jsonify({
            "message": "An asset with these details already exists at this base"
        }), 409

    return jsonify({
        "status": "success",
        "message": "Asset updated successfully",
        "asset": asset_to_dict(asset)
    }), 200


# ==========================================
# DELETE ASSET
# ==========================================

@assets_bp.route("/<int:asset_id>", methods=["DELETE"])
@jwt_required()
def delete_asset(asset_id):

    user = get_current_user()

    if not user:
        return jsonify({"message": "User not found"}), 404

    if user.role not in ["Admin", "Logistics Officer"]:
        return jsonify({"message": "Permission denied"}), 403

    asset = db.session.get(Asset, asset_id)

    if not asset:
        return jsonify({"message": "Asset not found"}), 404

    if user.role != "Admin" and asset.base_id != user.base_id:
        return jsonify({"message": "Access denied"}), 403

    try:
        add_audit_log(
            user,
            "Asset Deleted",
            asset,
            f"Deleted asset {asset.name}"
        )

        db.session.delete(asset)
        db.session.commit()

    except IntegrityError:
        db.session.rollback()
        return jsonify({
            "message": "Asset cannot be deleted because related records exist"
        }), 409

    return jsonify({
        "status": "success",
        "message": "Asset deleted successfully"
    }), 200
