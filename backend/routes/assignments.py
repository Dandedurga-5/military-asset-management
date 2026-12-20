
from datetime import date
from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity

from models import db, User, Asset, Assignment, AuditLog


assignments_bp = Blueprint("assignments", __name__)


def get_current_user():
    user_id = get_jwt_identity()

    try:
        user_id = int(user_id)
    except (TypeError, ValueError):
        return None

    return db.session.get(User, user_id)


def can_manage_assignments(user):
    return user and user.role in ["Admin", "Logistics Officer"]


def assignment_to_dict(assignment):
    return {
        "id": assignment.id,
        "asset_id": assignment.asset_id,
        "asset_name": assignment.asset.name if assignment.asset else None,
        "base_id": assignment.asset.base_id if assignment.asset else None,
        "base_name": (
            assignment.asset.base.name
            if assignment.asset and assignment.asset.base
            else None
        ),
        "personnel_name": assignment.personnel_name,
        "assigned_quantity": assignment.assigned_quantity,
        "expended_quantity": assignment.expended_quantity,
        "remaining_quantity": (
            assignment.assigned_quantity - assignment.expended_quantity
        ),
        "assigned_by": assignment.assigned_by,
        "assignment_date": (
            assignment.assignment_date.isoformat()
            if assignment.assignment_date else None
        ),
        "created_at": (
            assignment.created_at.isoformat()
            if assignment.created_at else None
        )
    }


def add_audit_log(user_id, action, assignment_id, details):
    log = AuditLog(
        user_id=user_id,
        action=action,
        entity_type="Assignment",
        entity_id=assignment_id,
        details=details
    )
    db.session.add(log)


def parse_assignment_date(value):
    if not value:
        return date.today()

    try:
        return date.fromisoformat(value)
    except (TypeError, ValueError):
        return None


# ==========================================
# GET ALL ASSIGNMENTS
# ==========================================

@assignments_bp.route("/", methods=["GET"])
@jwt_required()
def get_assignments():

    user = get_current_user()

    if not user:
        return jsonify({
            "status": "error",
            "message": "User not found"
        }), 401

    query = Assignment.query.join(Asset)

    if user.role != "Admin":
        query = query.filter(Asset.base_id == user.base_id)

    assignments = query.order_by(
        Assignment.assignment_date.desc(),
        Assignment.id.desc()
    ).all()

    return jsonify({
        "status": "success",
        "count": len(assignments),
        "assignments": [
            assignment_to_dict(item) for item in assignments
        ]
    }), 200


# ==========================================
# CREATE ASSIGNMENT
# ==========================================

@assignments_bp.route("/", methods=["POST"])
@jwt_required()
def create_assignment():

    user = get_current_user()

    if not user:
        return jsonify({
            "status": "error",
            "message": "User not found"
        }), 401

    if not can_manage_assignments(user):
        return jsonify({
            "status": "error",
            "message": "You do not have permission to create assignments"
        }), 403

    data = request.get_json(silent=True) or {}

    asset_id = data.get("asset_id")
    personnel_name = str(data.get("personnel_name", "")).strip()
    assigned_quantity = data.get("assigned_quantity")
    expended_quantity = data.get("expended_quantity", 0)
    assignment_date = parse_assignment_date(
        data.get("assignment_date")
    )

    if not asset_id or not personnel_name:
        return jsonify({
            "status": "error",
            "message": "Asset and personnel name are required"
        }), 400

    if len(personnel_name) > 150:
        return jsonify({
            "status": "error",
            "message": "Personnel name must not exceed 150 characters"
        }), 400

    try:
        asset_id = int(asset_id)
        assigned_quantity = int(assigned_quantity)
        expended_quantity = int(expended_quantity)
    except (TypeError, ValueError):
        return jsonify({
            "status": "error",
            "message": "Asset ID and quantities must be valid numbers"
        }), 400

    if assigned_quantity <= 0:
        return jsonify({
            "status": "error",
            "message": "Assigned quantity must be greater than zero"
        }), 400

    if expended_quantity < 0 or expended_quantity > assigned_quantity:
        return jsonify({
            "status": "error",
            "message": "Expended quantity must be between zero and assigned quantity"
        }), 400

    if not assignment_date:
        return jsonify({
            "status": "error",
            "message": "Invalid assignment date. Use YYYY-MM-DD."
        }), 400

    asset = db.session.get(Asset, asset_id)

    if not asset:
        return jsonify({
            "status": "error",
            "message": "Asset not found"
        }), 404

    if user.role != "Admin" and asset.base_id != user.base_id:
        return jsonify({
            "status": "error",
            "message": "You can only assign assets from your own base"
        }), 403

    if asset.quantity < assigned_quantity:
        return jsonify({
            "status": "error",
            "message": "Insufficient available asset quantity",
            "available_quantity": asset.quantity
        }), 409

    try:
        asset.quantity -= assigned_quantity

        assignment = Assignment(
            asset_id=asset.id,
            personnel_name=personnel_name,
            assigned_quantity=assigned_quantity,
            expended_quantity=expended_quantity,
            assigned_by=user.id,
            assignment_date=assignment_date
        )

        db.session.add(assignment)
        db.session.flush()

        add_audit_log(
            user.id,
            "CREATE",
            assignment.id,
            f"Assigned {assigned_quantity} units of {asset.name} to {personnel_name}"
        )

        db.session.commit()

        return jsonify({
            "status": "success",
            "message": "Assignment created successfully",
            "assignment": assignment_to_dict(assignment),
            "available_quantity": asset.quantity
        }), 201

    except Exception as error:
        db.session.rollback()

        return jsonify({
            "status": "error",
            "message": "Unable to create assignment",
            "details": str(error)
        }), 500


# ==========================================
# UPDATE ASSIGNMENT
# ==========================================

@assignments_bp.route("/<int:assignment_id>", methods=["PUT"])
@jwt_required()
def update_assignment(assignment_id):

    user = get_current_user()

    if not user:
        return jsonify({
            "status": "error",
            "message": "User not found"
        }), 401

    if not can_manage_assignments(user):
        return jsonify({
            "status": "error",
            "message": "You do not have permission to update assignments"
        }), 403

    assignment = db.session.get(Assignment, assignment_id)

    if not assignment:
        return jsonify({
            "status": "error",
            "message": "Assignment not found"
        }), 404

    asset = assignment.asset

    if user.role != "Admin" and asset.base_id != user.base_id:
        return jsonify({
            "status": "error",
            "message": "You can only update assignments from your own base"
        }), 403

    data = request.get_json(silent=True) or {}

    personnel_name = str(
        data.get("personnel_name", assignment.personnel_name)
    ).strip()

    try:
        new_assigned_quantity = int(
            data.get("assigned_quantity", assignment.assigned_quantity)
        )
        new_expended_quantity = int(
            data.get("expended_quantity", assignment.expended_quantity)
        )
    except (TypeError, ValueError):
        return jsonify({
            "status": "error",
            "message": "Quantities must be valid numbers"
        }), 400

    new_date = parse_assignment_date(
        data.get(
            "assignment_date",
            assignment.assignment_date.isoformat()
        )
    )

    if not personnel_name or len(personnel_name) > 150:
        return jsonify({
            "status": "error",
            "message": "Enter a valid personnel name (maximum 150 characters)"
        }), 400

    if new_assigned_quantity <= 0:
        return jsonify({
            "status": "error",
            "message": "Assigned quantity must be greater than zero"
        }), 400

    if (
        new_expended_quantity < 0
        or new_expended_quantity > new_assigned_quantity
    ):
        return jsonify({
            "status": "error",
            "message": "Expended quantity cannot exceed assigned quantity"
        }), 400

    if not new_date:
        return jsonify({
            "status": "error",
            "message": "Invalid assignment date. Use YYYY-MM-DD."
        }), 400

    quantity_difference = (
        new_assigned_quantity - assignment.assigned_quantity
    )

    if quantity_difference > 0 and asset.quantity < quantity_difference:
        return jsonify({
            "status": "error",
            "message": "Insufficient available stock for this update",
            "available_quantity": asset.quantity
        }), 409

    try:
        # More assigned units means less available stock.
        # Fewer assigned units means returned stock.
        asset.quantity -= quantity_difference

        assignment.personnel_name = personnel_name
        assignment.assigned_quantity = new_assigned_quantity
        assignment.expended_quantity = new_expended_quantity
        assignment.assignment_date = new_date

        add_audit_log(
            user.id,
            "UPDATE",
            assignment.id,
            f"Updated assignment for {personnel_name}"
        )

        db.session.commit()

        return jsonify({
            "status": "success",
            "message": "Assignment updated successfully",
            "assignment": assignment_to_dict(assignment),
            "available_quantity": asset.quantity
        }), 200

    except Exception as error:
        db.session.rollback()

        return jsonify({
            "status": "error",
            "message": "Unable to update assignment",
            "details": str(error)
        }), 500


# ==========================================
# DELETE ASSIGNMENT
# ==========================================

@assignments_bp.route("/<int:assignment_id>", methods=["DELETE"])
@jwt_required()
def delete_assignment(assignment_id):

    user = get_current_user()

    if not user:
        return jsonify({
            "status": "error",
            "message": "User not found"
        }), 401

    if not can_manage_assignments(user):
        return jsonify({
            "status": "error",
            "message": "You do not have permission to delete assignments"
        }), 403

    assignment = db.session.get(Assignment, assignment_id)

    if not assignment:
        return jsonify({
            "status": "error",
            "message": "Assignment not found"
        }), 404

    asset = assignment.asset

    if user.role != "Admin" and asset.base_id != user.base_id:
        return jsonify({
            "status": "error",
            "message": "You can only delete assignments from your own base"
        }), 403

    try:
        # Return only units that were assigned but not expended.
        remaining_quantity = (
            assignment.assigned_quantity - assignment.expended_quantity
        )

        asset.quantity += remaining_quantity

        add_audit_log(
            user.id,
            "DELETE",
            assignment.id,
            f"Deleted assignment for {assignment.personnel_name}; returned {remaining_quantity} units"
        )

        db.session.delete(assignment)
        db.session.commit()

        return jsonify({
            "status": "success",
            "message": "Assignment deleted successfully",
            "returned_quantity": remaining_quantity,
            "available_quantity": asset.quantity
        }), 200

    except Exception as error:
        db.session.rollback()

        return jsonify({
            "status": "error",
            "message": "Unable to delete assignment",
            "details": str(error)
        }), 500
