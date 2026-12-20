
from datetime import date

from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity

from models import db, User, Base, Asset, Transfer, AuditLog


transfers_bp = Blueprint("transfers", __name__)


# ==========================================
# HELPER FUNCTIONS
# ==========================================

def get_current_user():
    return db.session.get(User, int(get_jwt_identity()))


def transfer_to_dict(transfer):
    return {
        "id": transfer.id,
        "asset_id": transfer.asset_id,
        "asset_name": transfer.asset.name,
        "quantity": transfer.quantity,
        "source_base_id": transfer.source_base_id,
        "source_base": transfer.source_base.name,
        "destination_base_id": transfer.destination_base_id,
        "destination_base": transfer.destination_base.name,
        "status": transfer.status,
        "transferred_by": transfer.transferred_by,
        "transfer_date": transfer.transfer_date.isoformat(),
        "created_at": (
            transfer.created_at.isoformat()
            if transfer.created_at else None
        )
    }


def create_audit_log(user, transfer, action, details):
    db.session.add(AuditLog(
        user_id=user.id,
        action=action,
        entity_type="Transfer",
        entity_id=transfer.id,
        details=details
    ))


# ==========================================
# GET ALL TRANSFERS
# ==========================================

@transfers_bp.route("/", methods=["GET"])
@jwt_required()
def get_transfers():

    user = get_current_user()

    if not user:
        return jsonify({"message": "User not found"}), 404

    query = Transfer.query

    if user.role != "Admin":
        if user.base_id is None:
            return jsonify({
                "message": "No base assigned to this user"
            }), 400

        query = query.filter(
            db.or_(
                Transfer.source_base_id == user.base_id,
                Transfer.destination_base_id == user.base_id
            )
        )

    transfers = query.order_by(Transfer.id.desc()).all()

    return jsonify({
        "status": "success",
        "total": len(transfers),
        "transfers": [
            transfer_to_dict(item) for item in transfers
        ]
    }), 200


# ==========================================
# GET SINGLE TRANSFER
# ==========================================

@transfers_bp.route("/<int:transfer_id>", methods=["GET"])
@jwt_required()
def get_transfer(transfer_id):

    user = get_current_user()

    if not user:
        return jsonify({"message": "User not found"}), 404

    transfer = db.session.get(Transfer, transfer_id)

    if not transfer:
        return jsonify({"message": "Transfer not found"}), 404

    if user.role != "Admin":
        if user.base_id not in [
            transfer.source_base_id,
            transfer.destination_base_id
        ]:
            return jsonify({"message": "Access denied"}), 403

    return jsonify({
        "status": "success",
        "transfer": transfer_to_dict(transfer)
    }), 200


# ==========================================
# CREATE TRANSFER REQUEST
# ==========================================

@transfers_bp.route("/", methods=["POST"])
@jwt_required()
def create_transfer():

    user = get_current_user()

    if not user:
        return jsonify({"message": "User not found"}), 404

    if user.role not in ["Admin", "Logistics Officer"]:
        return jsonify({"message": "Permission denied"}), 403

    data = request.get_json(silent=True) or {}

    asset_id = data.get("asset_id")
    destination_base_id = data.get("destination_base_id")
    quantity = data.get("quantity")
    transfer_date = data.get("transfer_date", date.today().isoformat())

    if asset_id is None or destination_base_id is None or quantity is None:
        return jsonify({
            "message": "asset_id, destination_base_id and quantity are required"
        }), 400

    try:
        if any(isinstance(value, bool) for value in [
            asset_id, destination_base_id, quantity
        ]):
            raise ValueError

        asset_id = int(asset_id)
        destination_base_id = int(destination_base_id)
        quantity = int(quantity)

    except (ValueError, TypeError):
        return jsonify({
            "message": "Asset ID, destination base ID and quantity must be integers"
        }), 400

    if asset_id <= 0 or destination_base_id <= 0 or quantity <= 0:
        return jsonify({
            "message": "IDs and quantity must be positive"
        }), 400

    if not isinstance(transfer_date, str):
        return jsonify({"message": "Invalid transfer date"}), 400

    try:
        parsed_date = date.fromisoformat(transfer_date)
    except ValueError:
        return jsonify({
            "message": "Transfer date must use YYYY-MM-DD format"
        }), 400

    asset = db.session.get(Asset, asset_id)
    destination_base = db.session.get(Base, destination_base_id)

    if not asset:
        return jsonify({"message": "Asset not found"}), 404

    if not destination_base:
        return jsonify({"message": "Destination base not found"}), 404

    source_base_id = asset.base_id

    if user.role != "Admin" and source_base_id != user.base_id:
        return jsonify({"message": "You can only transfer assets from your own base"}), 403

    if source_base_id == destination_base_id:
        return jsonify({
            "message": "Source and destination bases must be different"
        }), 400

    if asset.quantity < quantity:
        return jsonify({
            "message": "Insufficient inventory at source base",
            "available_quantity": asset.quantity
        }), 400

    try:
        transfer = Transfer(
            asset_id=asset.id,
            source_base_id=source_base_id,
            destination_base_id=destination_base_id,
            quantity=quantity,
            status="Pending",
            transferred_by=user.id,
            transfer_date=parsed_date
        )

        db.session.add(transfer)
        db.session.flush()

        create_audit_log(
            user,
            transfer,
            "Transfer Created",
            f"Transfer request created for {quantity} units of "
            f"{asset.name} from {asset.base.name} to "
            f"{destination_base.name}"
        )

        db.session.commit()

        return jsonify({
            "status": "success",
            "message": "Transfer request created successfully",
            "transfer": transfer_to_dict(transfer)
        }), 201

    except Exception:
        db.session.rollback()

        return jsonify({
            "status": "error",
            "message": "Unable to create transfer request"
        }), 500


# ==========================================
# UPDATE TRANSFER STATUS
# ==========================================

@transfers_bp.route("/<int:transfer_id>/status", methods=["PATCH"])
@jwt_required()
def update_transfer_status(transfer_id):

    user = get_current_user()

    if not user:
        return jsonify({"message": "User not found"}), 404

    if user.role not in ["Admin", "Logistics Officer"]:
        return jsonify({"message": "Permission denied"}), 403

    transfer = db.session.get(Transfer, transfer_id)

    if not transfer:
        return jsonify({"message": "Transfer not found"}), 404

    if user.role != "Admin" and user.base_id != transfer.source_base_id:
        return jsonify({
            "message": "Only the source base Logistics Officer or Admin can update this transfer"
        }), 403

    if transfer.status != "Pending":
        return jsonify({
            "message": "Only pending transfers can be updated",
            "current_status": transfer.status
        }), 409

    data = request.get_json(silent=True) or {}
    new_status = data.get("status")

    if new_status not in ["Completed", "Cancelled"]:
        return jsonify({
            "message": "Status must be Completed or Cancelled"
        }), 400

    try:
        if new_status == "Completed":

            source_asset = db.session.get(Asset, transfer.asset_id)

            if not source_asset:
                return jsonify({
                    "message": "Source asset record not found"
                }), 404

            if source_asset.quantity < transfer.quantity:
                return jsonify({
                    "message": "Insufficient source inventory to complete transfer",
                    "available_quantity": source_asset.quantity,
                    "requested_quantity": transfer.quantity
                }), 409

            # Find the same asset category at the destination base.
            destination_asset = Asset.query.filter_by(
                name=source_asset.name,
                category_id=source_asset.category_id,
                base_id=transfer.destination_base_id
            ).first()

            # Deduct quantity from source inventory.
            source_asset.quantity -= transfer.quantity

            # Add quantity to destination inventory.
            if destination_asset:
                destination_asset.quantity += transfer.quantity
            else:
                destination_asset = Asset(
                    name=source_asset.name,
                    category_id=source_asset.category_id,
                    base_id=transfer.destination_base_id,
                    quantity=transfer.quantity,
                    unit=source_asset.unit
                )
                db.session.add(destination_asset)

            details = (
                f"Transferred {transfer.quantity} units of "
                f"{source_asset.name} from "
                f"{transfer.source_base.name} to "
                f"{transfer.destination_base.name}"
            )

        else:
            details = (
                f"Transfer #{transfer.id} was cancelled. "
                f"No inventory was changed."
            )

        transfer.status = new_status

        create_audit_log(
            user,
            transfer,
            f"Transfer {new_status}",
            details
        )

        db.session.commit()

        return jsonify({
            "status": "success",
            "message": f"Transfer {new_status.lower()} successfully",
            "transfer": transfer_to_dict(transfer)
        }), 200

    except Exception:
        db.session.rollback()

        return jsonify({
            "status": "error",
            "message": "Unable to update transfer"
        }), 500
