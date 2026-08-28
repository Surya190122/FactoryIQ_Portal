"""
Module E: After-Sales Service (RMA/Repair/Warranty/Spare Parts)
"""
from datetime import datetime

from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Text
from sqlalchemy.orm import relationship

from app.database import Base


class RMA(Base):
    """RMA intake -- self-service request, reason codes, shipment routing."""
    __tablename__ = "rmas"

    id = Column(Integer, primary_key=True, index=True)
    rma_number = Column(String, nullable=False, unique=True)
    customer_account_id = Column(Integer, ForeignKey("customer_accounts.id"))
    part_number = Column(String, nullable=False)
    reason_code = Column(String, nullable=False)
    status = Column(String, default="Requested")  # Requested/Approved/InTransit/Received/Closed
    created_at = Column(DateTime, default=datetime.utcnow)

    repair_cases = relationship("RepairCase", back_populates="rma", cascade="all,delete-orphan")


class RepairCase(Base):
    """Repair visibility -- diagnostics, final test results, outbound tracking."""
    __tablename__ = "repair_cases"

    id = Column(Integer, primary_key=True, index=True)
    rma_id = Column(Integer, ForeignKey("rmas.id"))
    diagnosis = Column(Text, nullable=True)
    action_taken = Column(String, nullable=True)  # Repaired/Replaced/NoFaultFound/Scrapped
    final_test_result = Column(String, nullable=True)  # Pass/Fail
    status = Column(String, default="Diagnosing")  # Diagnosing/Repairing/Testing/Shipped
    outbound_tracking_number = Column(String, nullable=True)

    rma = relationship("RMA", back_populates="repair_cases")


class WarrantyClaim(Base):
    """Warranty handling -- coverage checks, claims workflow."""
    __tablename__ = "warranty_claims"

    id = Column(Integer, primary_key=True, index=True)
    rma_id = Column(Integer, ForeignKey("rmas.id"), nullable=True)
    claim_number = Column(String, nullable=False, unique=True)
    coverage_status = Column(String, default="Pending")  # Covered/NotCovered/Pending
    approval_status = Column(String, default="Pending")  # Pending/Approved/Denied
    notes = Column(Text, nullable=True)


class SparePartOrder(Base):
    """Spare parts -- catalog/quote/approval/ordering/delivery tracking."""
    __tablename__ = "spare_part_orders"

    id = Column(Integer, primary_key=True, index=True)
    customer_account_id = Column(Integer, ForeignKey("customer_accounts.id"))
    part_number = Column(String, nullable=False)
    quantity = Column(Integer, default=1)
    quote_amount = Column(String, nullable=True)
    approval_status = Column(String, default="Quoted")  # Quoted/Approved/Ordered/Delivered
    eta = Column(DateTime, nullable=True)


class EOLNotice(Base):
    """End-of-Life notice: last-time-buy, redesign/migration coordination."""
    __tablename__ = "eol_notices"

    id = Column(Integer, primary_key=True, index=True)
    part_number = Column(String, nullable=False)
    ltb_date = Column(DateTime, nullable=True)  # last-time-buy date
    replacement_part_number = Column(String, nullable=True)
    migration_notes = Column(Text, nullable=True)
    status = Column(String, default="Announced")  # Announced/LTBOpen/Discontinued
