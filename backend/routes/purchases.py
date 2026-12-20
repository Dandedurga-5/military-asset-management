
from datetime import date

from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from sqlalchemy.exc import IntegrityError

from models import db, User, Asset, Purchase, AuditLog

purchases_bp = Blueprint("purchases", __name__)


def get_current_user():
    return db.session.get(User, int(get_jwt_identity()))


def purchase_to_dict(purchase):
    return {
        "id": purchase.id,
        "asset_id": purchase.asset_id,
        "asset_name": purchase.asset.name,
        "base_id": purchase.asset.base_id,
        "base_name": purchase.asset.base.name,
        "quantity": purchase.quantity,
        "total_cost": purchase.total_cost,
        "purchase_date": purchase.purchase_date.isoformat(),
        "recorded_by": purchase.recorded_by,
        "created_at": (
            purchase.created_at.isoformat()
            if purchase.created_at else None
        )
    }


def add_audit_log(user, purchase, action, details):
    db.session.add(AuditLog(
        user_id=user.id,
        action=action,
        entity_type="Purchase",
        entity_id=purchase.id,
        details=details
    ))


# ==========================================
# GET ALL PURCHASES
# ==========================================

@purchases_bp.route("/", methods=["GET"])
@jwt_required()
def get_purchases():

    user = get_current_user()

    if not user:
        return jsonify({"message": "User not found"}), 404

    query = Purchase.query.join(Asset)

    if user.role != "Admin":
        if user.base_id is None:
            return jsonify({
                "message": "No base assigned to this user"
            }), 400

        query = query.filter(Asset.base_id == user.base_id)

    purchases = query.order_by(
        Purchase.id.desc()
    ).all()

    return jsonify({
        "status": "success",
        "total": len(purchases),
        "purchases": [
            purchase_to_dict(purchase)
            for purchase in purchases
        ]
    }), 200


# ==========================================
# GET SINGLE PURCHASE
# ==========================================

@purchases_bp.route("/<int:purchase_id>", methods=["GET"])
@jwt_required()
def get_purchase(purchase_id):

    user = get_current_user()

    if not user:
        return jsonify({"message": "User not found"}), 404

    purchase = db.session.get(Purchase, purchase_id)

    if not purchase:
        return jsonify({"message": "Purchase not found"}), 404

    if user.role != "Admin" and purchase.asset.base_id != user.base_id:
        return jsonify({"message": "Access denied"}), 403

    return jsonify({
        "status": "success",
        "purchase": purchase_to_dict(purchase)
    }), 200


# ==========================================
# CREATE PURCHASE
# ==========================================

@purchases_bp.route("/", methods=["POST"])
@jwt_required()
def create_purchase():

    user = get_current_user()

    if not user:
        return jsonify({"message": "User not found"}), 404

    if user.role not in ["Admin", "Logistics Officer"]:
        return jsonify({"message": "Permission denied"}), 403

    data = request.get_json(silent=True) or {}

    asset_id = data.get("asset_id")
    quantity = data.get("quantity")
    total_cost = data.get("total_cost", 0)
    purchase_date = data.get("purchase_date")

    # Validate required fields
    if asset_id is None or quantity is None or not purchase_date:
        return jsonify({
            "message": "asset_id, quantity and purchase_date are required"
        }), 400

    # Validate numeric fields
    try:
        if isinstance(asset_id, bool) or isinstance(quantity, bool):
            raise ValueError

        asset_id = int(asset_id)
        quantity = int(quantity)
        total_cost = float(total_cost)

    except (ValueError, TypeError):
        return jsonify({
            "message": "Invalid asset_id, quantity or total_cost"
        }), 400

    if asset_id <= 0 or quantity <= 0:
        return jsonify({
            "message": "Asset ID and purchase quantity must be positive"
        }), 400

    if total_cost < 0:
        return jsonify({
            "message": "Total cost cannot be negative"
        }), 400

    if not isinstance(purchase_date, str):
        return jsonify({"message": "Invalid purchase date"}), 400

    try:
        parsed_date = date.fromisoformat(purchase_date)
    except ValueError:
        return jsonify({
            "message": "Purchase date must use YYYY-MM-DD format"
        }), 400

    # Find the asset
    asset = db.session.get(Asset, asset_id)

    if not asset:
        return jsonify({"message": "Asset not found"}), 404

    # Check base-level access
    if user.role != "Admin" and asset.base_id != user.base_id:
        return jsonify({"message": "Access denied"}), 403

    try:
        # Create purchase record
        purchase = Purchase(
            asset_id=asset.id,
            quantity=quantity,
            total_cost=total_cost,
            purchase_date=parsed_date,
            recorded_by=user.id
        )

        # Increase inventory
        asset.quantity += quantity

        db.session.add(purchase)
        db.session.flush()

        # Record activity
        add_audit_log(
            user,
            purchase,
            "Purchase Created",
            f"Purchased {quantity} units of {asset.name}. "
            f"Total cost: {total_cost}"
        )

        db.session.commit()

        return jsonify({
            "status": "success",
            "message": "Purchase recorded and inventory updated",
            "purchase": purchase_to_dict(purchase),
            "updated_inventory_quantity": asset.quantity
        }), 201

    except Exception:
        db.session.rollback()

        return jsonify({
            "status": "error",
            "message": "Unable to process purchase"
        }), 500


# ==========================================
# DELETE PURCHASE
# ==========================================

@purchases_bp.route("/<int:purchase_id>", methods=["DELETE"])
@jwt_required()
def delete_purchase(purchase_id):

    user = get_current_user()

    if not user:
        return jsonify({"message": "User not found"}), 404

    if user.role not in ["Admin", "Logistics Officer"]:
        return jsonify({"message": "Permission denied"}), 403

    purchase = db.session.get(Purchase, purchase_id)

    if not purchase:
        return jsonify({"message": "Purchase not found"}), 404

    asset = purchase.asset

    if user.role != "Admin" and asset.base_id != user.base_id:
        return jsonify({"message": "Access denied"}), 403

    # Prevent deletion if it would make stock negative.
    if asset.quantity < purchase.quantity:
        return jsonify({
            "message": "Purchase cannot be reversed because some "
                       "purchased stock has already been used or transferred"
        }), 409

    try:
        # Reverse the inventory increase.
        asset.quantity -= purchase.quantity

        db.session.add(AuditLog(
            user_id=user.id,
            action="Purchase Deleted",
            entity_type="Purchase",
            entity_id=purchase.id,
            details=f"Deleted purchase of {purchase.quantity} "
                    f"units of {asset.name}"
        ))

        db.session.delete(purchase)
        db.session.commit()

        return jsonify({
            "status": "success",
            "message": "Purchase deleted and inventory adjusted",
            "updated_inventory_quantity": asset.quantity
        }), 200

    except Exception:
        db.session.rollback()

        return jsonify({
            "status": "error",
            "message": "Unable to delete purchase"
        }), 500
