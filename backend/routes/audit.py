
from flask import Blueprint, jsonify, request
from flask_jwt_extended import jwt_required, get_jwt_identity
from sqlalchemy import desc

from models import db, User, AuditLog

audit_bp = Blueprint("audit", __name__)


def get_current_user():
    return db.session.get(User, int(get_jwt_identity()))


@audit_bp.route("/", methods=["GET"])
@jwt_required()
def get_audit_logs():

    user = get_current_user()

    if not user:
        return jsonify({
            "status": "error",
            "message": "User not found"
        }), 404

    # Only Admin can access the complete audit log.
    query = AuditLog.query

    if user.role != "Admin":
        if user.base_id is None:
            return jsonify({
                "status": "error",
                "message": "No base is assigned to this user"
            }), 400

        query = query.join(
            User,
            AuditLog.user_id == User.id
        ).filter(
            User.base_id == user.base_id
        )

    # Search filter
    search = request.args.get("search", "").strip()

    if search:
        pattern = f"%{search}%"

        query = query.filter(
            db.or_(
                AuditLog.action.ilike(pattern),
                AuditLog.entity_type.ilike(pattern),
                AuditLog.details.ilike(pattern)
            )
        )

    # Action filter
    action = request.args.get("action", "").strip()

    if action:
        query = query.filter(
            AuditLog.action == action
        )

    # Entity filter
    entity_type = request.args.get(
        "entity_type", ""
    ).strip()

    if entity_type:
        query = query.filter(
            AuditLog.entity_type == entity_type
        )

    # Pagination
    try:
        page = max(1, int(request.args.get("page", 1)))
        per_page = min(
            100,
            max(1, int(request.args.get("per_page", 20)))
        )
    except ValueError:
        return jsonify({
            "status": "error",
            "message": "Page and per_page must be valid integers"
        }), 400

    pagination = query.order_by(
        desc(AuditLog.created_at),
        desc(AuditLog.id)
    ).paginate(
        page=page,
        per_page=per_page,
        error_out=False
    )

    logs = []

    for log in pagination.items:

        logs.append({
            "id": log.id,
            "user_id": log.user_id,
            "user_name": (
                log.user.name if log.user else "System"
            ),
            "user_email": (
                log.user.email if log.user else None
            ),
            "user_role": (
                log.user.role if log.user else None
            ),
            "action": log.action,
            "entity_type": log.entity_type,
            "entity_id": log.entity_id,
            "details": log.details,
            "created_at": (
                log.created_at.isoformat()
                if log.created_at else None
            )
        })

    return jsonify({
        "status": "success",
        "audit_logs": logs,
        "pagination": {
            "page": pagination.page,
            "per_page": pagination.per_page,
            "total_records": pagination.total,
            "total_pages": pagination.pages,
            "has_next": pagination.has_next,
            "has_previous": pagination.has_prev
        }
    }), 200


@audit_bp.route("/filters", methods=["GET"])
@jwt_required()
def get_audit_filters():

    user = get_current_user()

    if not user:
        return jsonify({
            "status": "error",
            "message": "User not found"
        }), 404

    query = AuditLog.query

    if user.role != "Admin":

        if user.base_id is None:
            return jsonify({
                "status": "error",
                "message": "No base is assigned to this user"
            }), 400

        query = query.join(
            User,
            AuditLog.user_id == User.id
        ).filter(
            User.base_id == user.base_id
        )

    actions = [
        row[0]
        for row in query.with_entities(
            AuditLog.action
        ).distinct().order_by(
            AuditLog.action
        ).all()
    ]

    entity_types = [
        row[0]
        for row in query.with_entities(
            AuditLog.entity_type
        ).distinct().order_by(
            AuditLog.entity_type
        ).all()
    ]

    return jsonify({
        "status": "success",
        "actions": actions,
        "entity_types": entity_types
    }), 200
