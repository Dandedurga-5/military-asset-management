
from flask import Blueprint, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from sqlalchemy import func, desc

from models import (
    db,
    User,
    Asset,
    AssetCategory,
    Base,
    Purchase,
    Transfer,
    Assignment,
    AuditLog
)

dashboard_bp = Blueprint("dashboard", __name__)


def get_current_user():
    return db.session.get(User, int(get_jwt_identity()))


@dashboard_bp.route("/", methods=["GET"])
@jwt_required()
def get_dashboard():

    user = get_current_user()

    if not user:
        return jsonify({"message": "User not found"}), 404

    # Apply base-level access restrictions.
    asset_query = Asset.query
    purchase_query = Purchase.query.join(Asset)
    assignment_query = Assignment.query.join(Asset)
    transfer_query = Transfer.query
    audit_query = AuditLog.query

    if user.role != "Admin":

        if user.base_id is None:
            return jsonify({
                "message": "No base is assigned to this user"
            }), 400

        asset_query = asset_query.filter(
            Asset.base_id == user.base_id
        )

        purchase_query = purchase_query.filter(
            Asset.base_id == user.base_id
        )

        assignment_query = assignment_query.filter(
            Asset.base_id == user.base_id
        )

        transfer_query = transfer_query.filter(
            (Transfer.source_base_id == user.base_id) |
            (Transfer.destination_base_id == user.base_id)
        )

        audit_query = audit_query.join(
            User,
            AuditLog.user_id == User.id
        ).filter(User.base_id == user.base_id)

    # --------------------------------------
    # INVENTORY SUMMARY
    # --------------------------------------

    total_asset_types = asset_query.count()

    total_quantity = db.session.query(
        func.coalesce(func.sum(Asset.quantity), 0)
    )

    if user.role != "Admin":
        total_quantity = total_quantity.filter(
            Asset.base_id == user.base_id
        )

    total_quantity = int(total_quantity.scalar() or 0)

    # --------------------------------------
    # PURCHASE SUMMARY
    # --------------------------------------

    total_purchases = purchase_query.count()

    total_purchased_quantity = purchase_query.with_entities(
        func.coalesce(func.sum(Purchase.quantity), 0)
    ).scalar()

    total_purchase_cost = purchase_query.with_entities(
        func.coalesce(func.sum(Purchase.total_cost), 0)
    ).scalar()

    # --------------------------------------
    # ASSIGNMENT SUMMARY
    # --------------------------------------

    total_assignments = assignment_query.count()

    assigned_quantity = assignment_query.with_entities(
        func.coalesce(func.sum(Assignment.assigned_quantity), 0)
    ).scalar()

    expended_quantity = assignment_query.with_entities(
        func.coalesce(func.sum(Assignment.expended_quantity), 0)
    ).scalar()

    # --------------------------------------
    # TRANSFER SUMMARY
    # --------------------------------------

    total_transfers = transfer_query.count()

    pending_transfers = transfer_query.filter_by(
        status="Pending"
    ).count()

    completed_transfers = transfer_query.filter_by(
        status="Completed"
    ).count()

    cancelled_transfers = transfer_query.filter_by(
        status="Cancelled"
    ).count()

    # --------------------------------------
    # CATEGORY-WISE INVENTORY
    # --------------------------------------

    category_query = db.session.query(
        AssetCategory.name,
        func.coalesce(func.sum(Asset.quantity), 0).label("quantity")
    ).join(
        Asset,
        Asset.category_id == AssetCategory.id
    )

    if user.role != "Admin":
        category_query = category_query.filter(
            Asset.base_id == user.base_id
        )

    category_data = category_query.group_by(
        AssetCategory.id,
        AssetCategory.name
    ).all()

    category_summary = [
        {
            "category": row.name,
            "quantity": int(row.quantity)
        }
        for row in category_data
    ]

    # --------------------------------------
    # BASE-WISE INVENTORY
    # --------------------------------------

    base_query = db.session.query(
        Base.name,
        func.coalesce(func.sum(Asset.quantity), 0).label("quantity")
    ).outerjoin(
        Asset,
        Asset.base_id == Base.id
    )

    if user.role != "Admin":
        base_query = base_query.filter(
            Base.id == user.base_id
        )

    base_data = base_query.group_by(
        Base.id,
        Base.name
    ).all()

    base_summary = [
        {
            "base": row.name,
            "quantity": int(row.quantity)
        }
        for row in base_data
    ]

    # --------------------------------------
    # RECENT ACTIVITY
    # --------------------------------------

    recent_logs = audit_query.order_by(
        desc(AuditLog.created_at)
    ).limit(10).all()

    recent_activity = [
        {
            "id": log.id,
            "action": log.action,
            "entity_type": log.entity_type,
            "entity_id": log.entity_id,
            "details": log.details,
            "created_at": (
                log.created_at.isoformat()
                if log.created_at else None
            )
        }
        for log in recent_logs
    ]

    # --------------------------------------
    # FINAL DASHBOARD RESPONSE
    # --------------------------------------

    return jsonify({
        "status": "success",

        "inventory": {
            "total_asset_types": total_asset_types,
            "total_quantity": total_quantity
        },

        "purchases": {
            "total_purchase_records": total_purchases,
            "total_purchased_quantity": int(
                total_purchased_quantity or 0
            ),
            "total_purchase_cost": float(
                total_purchase_cost or 0
            )
        },

        "assignments": {
            "total_assignments": total_assignments,
            "assigned_quantity": int(assigned_quantity or 0),
            "expended_quantity": int(expended_quantity or 0)
        },

        "transfers": {
            "total_transfers": total_transfers,
            "pending": pending_transfers,
            "completed": completed_transfers,
            "cancelled": cancelled_transfers
        },

        "category_summary": category_summary,

        "base_summary": base_summary,

        "recent_activity": recent_activity

    }), 200
