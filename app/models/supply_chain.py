"""
Module D: Supply Chain & Materials Visibility
PO/supplier tracking, inventory, logistics/shipment tracking, forecasts/obsolescence.
"""
from datetime import datetime

from sqlalchemy import Column, Integer, String, Float, DateTime, ForeignKey, Text
from sqlalchemy.orm import relationship

from app.database import Base


class Supplier(Base):
    __tablename__ = "suppliers"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False, unique=True)
    scorecard_rating = Column(Float, nullable=True)  # supplier scorecards
    quality_rating = Column(Float, nullable=True)
    delivery_rating = Column(Float, nullable=True)

    purchase_orders = relationship("PurchaseOrder", back_populates="supplier")


class PurchaseOrder(Base):
    __tablename__ = "purchase_orders"

    id = Column(Integer, primary_key=True, index=True)
    po_number = Column(String, nullable=False, unique=True)
    supplier_id = Column(Integer, ForeignKey("suppliers.id"))
    status = Column(String, default="Open")  # Open/PartiallyReceived/Received/Closed
    expected_date = Column(DateTime, nullable=True)
    lead_time_days = Column(Integer, nullable=True)

    supplier = relationship("Supplier", back_populates="purchase_orders")
    inventory_items = relationship("InventoryItem", back_populates="purchase_order")


class InventoryItem(Base):
    """Inventory Item/Lot -- global stock, allocated vs available, consignment."""
    __tablename__ = "inventory_items"

    id = Column(Integer, primary_key=True, index=True)
    part_number = Column(String, nullable=False)
    lot_number = Column(String, nullable=True)
    site_id = Column(Integer, ForeignKey("sites.id"), nullable=True)
    purchase_order_id = Column(Integer, ForeignKey("purchase_orders.id"), nullable=True)
    quantity_on_hand = Column(Integer, default=0)
    quantity_allocated = Column(Integer, default=0)
    is_consignment = Column(Integer, default=0)  # 0/1 boolean flag
    min_threshold = Column(Integer, nullable=True)  # feeds low-stock alerts
    max_threshold = Column(Integer, nullable=True)
    obsolescence_status = Column(String, default="Active")  # Active/NRND/EOL

    site = relationship("Site")
    purchase_order = relationship("PurchaseOrder", back_populates="inventory_items")


class Shipment(Base):
    """Logistics/shipment tracking -- global visibility + milestones."""
    __tablename__ = "shipments"

    id = Column(Integer, primary_key=True, index=True)
    shipment_number = Column(String, nullable=False, unique=True)
    origin_site_id = Column(Integer, ForeignKey("sites.id"), nullable=True)
    destination = Column(String, nullable=True)
    status = Column(String, default="Preparing")  # Preparing/InTransit/CustomsHold/Delivered
    customs_status = Column(String, nullable=True)
    eta = Column(DateTime, nullable=True)
    carrier = Column(String, nullable=True)


class Forecast(Base):
    """Forecast/capacity commitments and delivery ETA accuracy tracking."""
    __tablename__ = "forecasts"

    id = Column(Integer, primary_key=True, index=True)
    part_number = Column(String, nullable=False)
    period = Column(String, nullable=False)  # e.g. "2026-Q3"
    forecast_qty = Column(Integer, default=0)
    committed_qty = Column(Integer, default=0)
    actual_delivered_qty = Column(Integer, nullable=True)
    notes = Column(Text, nullable=True)
