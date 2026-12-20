
from datetime import datetime, timezone

from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash
from sqlalchemy import CheckConstraint, UniqueConstraint


db = SQLAlchemy()


def current_time():
    return datetime.now(timezone.utc)


# ==========================================
# USER MODEL
# ==========================================

class User(db.Model):

    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)

    name = db.Column(db.String(100), nullable=False)

    email = db.Column(
        db.String(150),
        unique=True,
        nullable=False,
        index=True
    )

    password_hash = db.Column(db.String(255), nullable=False)

    role = db.Column(
        db.String(50),
        nullable=False,
        default="Logistics Officer"
    )

    base_id = db.Column(
        db.Integer,
        db.ForeignKey("bases.id"),
        nullable=True
    )

    created_at = db.Column(
        db.DateTime(timezone=True),
        default=current_time,
        nullable=False
    )

    base = db.relationship(
        "Base",
        back_populates="users"
    )

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    def to_dict(self):
        return {
            "id": self.id,
            "name": self.name,
            "email": self.email,
            "role": self.role,
            "base_id": self.base_id,
            "base_name": self.base.name if self.base else None,
            "created_at": (
                self.created_at.isoformat()
                if self.created_at else None
            )
        }


# ==========================================
# BASE MODEL
# ==========================================

class Base(db.Model):

    __tablename__ = "bases"

    id = db.Column(db.Integer, primary_key=True)

    name = db.Column(
        db.String(100),
        unique=True,
        nullable=False
    )

    location = db.Column(db.String(150), nullable=False)

    created_at = db.Column(
        db.DateTime(timezone=True),
        default=current_time,
        nullable=False
    )

    users = db.relationship(
        "User",
        back_populates="base"
    )

    assets = db.relationship(
        "Asset",
        back_populates="base"
    )


# ==========================================
# ASSET CATEGORY MODEL
# ==========================================

class AssetCategory(db.Model):

    __tablename__ = "asset_categories"

    id = db.Column(db.Integer, primary_key=True)

    name = db.Column(
        db.String(100),
        unique=True,
        nullable=False
    )

    description = db.Column(db.Text, nullable=True)

    assets = db.relationship(
        "Asset",
        back_populates="category"
    )


# ==========================================
# ASSET MODEL
# ==========================================

class Asset(db.Model):

    __tablename__ = "assets"

    id = db.Column(db.Integer, primary_key=True)

    name = db.Column(db.String(150), nullable=False)

    category_id = db.Column(
        db.Integer,
        db.ForeignKey("asset_categories.id"),
        nullable=False
    )

    base_id = db.Column(
        db.Integer,
        db.ForeignKey("bases.id"),
        nullable=False
    )

    quantity = db.Column(
        db.Integer,
        nullable=False,
        default=0
    )

    unit = db.Column(
        db.String(50),
        nullable=False,
        default="Units"
    )

    created_at = db.Column(
        db.DateTime(timezone=True),
        default=current_time,
        nullable=False
    )

    category = db.relationship(
        "AssetCategory",
        back_populates="assets"
    )

    base = db.relationship(
        "Base",
        back_populates="assets"
    )

    purchases = db.relationship(
        "Purchase",
        back_populates="asset"
    )

    transfers = db.relationship(
        "Transfer",
        back_populates="asset"
    )

    assignments = db.relationship(
        "Assignment",
        back_populates="asset"
    )

    __table_args__ = (
        CheckConstraint(
            "quantity >= 0",
            name="check_asset_quantity"
        ),
        UniqueConstraint(
            "name",
            "category_id",
            "base_id",
            name="unique_asset_per_base"
        )
    )


# ==========================================
# PURCHASE MODEL
# ==========================================

class Purchase(db.Model):

    __tablename__ = "purchases"

    id = db.Column(db.Integer, primary_key=True)

    asset_id = db.Column(
        db.Integer,
        db.ForeignKey("assets.id"),
        nullable=False
    )

    quantity = db.Column(
        db.Integer,
        nullable=False
    )

    total_cost = db.Column(
        db.Float,
        nullable=False,
        default=0
    )

    purchase_date = db.Column(
        db.Date,
        nullable=False
    )

    recorded_by = db.Column(
        db.Integer,
        db.ForeignKey("users.id"),
        nullable=False
    )

    created_at = db.Column(
        db.DateTime(timezone=True),
        default=current_time,
        nullable=False
    )

    asset = db.relationship(
        "Asset",
        back_populates="purchases"
    )

    __table_args__ = (
        CheckConstraint(
            "quantity > 0",
            name="check_purchase_quantity"
        ),
        CheckConstraint(
            "total_cost >= 0",
            name="check_purchase_cost"
        )
    )


# ==========================================
# TRANSFER MODEL
# ==========================================

class Transfer(db.Model):

    __tablename__ = "transfers"

    id = db.Column(db.Integer, primary_key=True)

    asset_id = db.Column(
        db.Integer,
        db.ForeignKey("assets.id"),
        nullable=False
    )

    source_base_id = db.Column(
        db.Integer,
        db.ForeignKey("bases.id"),
        nullable=False
    )

    destination_base_id = db.Column(
        db.Integer,
        db.ForeignKey("bases.id"),
        nullable=False
    )

    quantity = db.Column(
        db.Integer,
        nullable=False
    )

    status = db.Column(
        db.String(30),
        nullable=False,
        default="Pending"
    )

    transferred_by = db.Column(
        db.Integer,
        db.ForeignKey("users.id"),
        nullable=False
    )

    transfer_date = db.Column(
        db.Date,
        nullable=False
    )

    created_at = db.Column(
        db.DateTime(timezone=True),
        default=current_time,
        nullable=False
    )

    asset = db.relationship(
        "Asset",
        back_populates="transfers"
    )

    source_base = db.relationship(
        "Base",
        foreign_keys=[source_base_id]
    )

    destination_base = db.relationship(
        "Base",
        foreign_keys=[destination_base_id]
    )

    __table_args__ = (
        CheckConstraint(
            "quantity > 0",
            name="check_transfer_quantity"
        ),
        CheckConstraint(
            "source_base_id != destination_base_id",
            name="check_transfer_bases"
        )
    )


# ==========================================
# ASSIGNMENT MODEL
# ==========================================

class Assignment(db.Model):

    __tablename__ = "assignments"

    id = db.Column(db.Integer, primary_key=True)

    asset_id = db.Column(
        db.Integer,
        db.ForeignKey("assets.id"),
        nullable=False
    )

    personnel_name = db.Column(
        db.String(150),
        nullable=False
    )

    assigned_quantity = db.Column(
        db.Integer,
        nullable=False
    )

    expended_quantity = db.Column(
        db.Integer,
        nullable=False,
        default=0
    )

    assigned_by = db.Column(
        db.Integer,
        db.ForeignKey("users.id"),
        nullable=False
    )

    assignment_date = db.Column(
        db.Date,
        nullable=False
    )

    created_at = db.Column(
        db.DateTime(timezone=True),
        default=current_time,
        nullable=False
    )

    asset = db.relationship(
        "Asset",
        back_populates="assignments"
    )

    __table_args__ = (
        CheckConstraint(
            "assigned_quantity > 0",
            name="check_assigned_quantity"
        ),
        CheckConstraint(
            "expended_quantity >= 0",
            name="check_expended_quantity"
        ),
        CheckConstraint(
            "expended_quantity <= assigned_quantity",
            name="check_expended_not_above_assigned"
        )
    )


# ==========================================
# AUDIT LOG MODEL
# ==========================================

class AuditLog(db.Model):

    __tablename__ = "audit_logs"

    id = db.Column(db.Integer, primary_key=True)

    user_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id"),
        nullable=True
    )

    action = db.Column(
        db.String(100),
        nullable=False
    )

    entity_type = db.Column(
        db.String(100),
        nullable=False
    )

    entity_id = db.Column(
        db.Integer,
        nullable=True
    )

    details = db.Column(db.Text, nullable=True)

    created_at = db.Column(
        db.DateTime(timezone=True),
        default=current_time,
        nullable=False
    )

    user = db.relationship("User")
