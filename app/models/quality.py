"""
Module C: Quality Management & Compliance
NCR/CAPA workflows, audits, certification/document library, SPC quality analytics.
"""
from datetime import datetime

from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Text, Float
from sqlalchemy.orm import relationship

from app.database import Base


class NCR(Base):
    """Non-Conformance Report."""
    __tablename__ = "ncrs"

    id = Column(Integer, primary_key=True, index=True)
    ncr_number = Column(String, nullable=False, unique=True)
    project_id = Column(Integer, ForeignKey("projects.id"), nullable=True)
    work_order_id = Column(Integer, ForeignKey("work_orders.id"), nullable=True)
    description = Column(Text, nullable=False)
    severity = Column(String, default="Minor")  # Minor/Major/Critical
    status = Column(String, default="Open")  # Open/Contained/Closed
    defect_code = Column(String, nullable=True)  # feeds Pareto analytics
    raised_by = Column(String)
    created_at = Column(DateTime, default=datetime.utcnow)

    capas = relationship("CAPA", back_populates="ncr", cascade="all,delete-orphan")


class CAPA(Base):
    """Corrective/Preventive Action, 8D-style workflow."""
    __tablename__ = "capas"

    id = Column(Integer, primary_key=True, index=True)
    ncr_id = Column(Integer, ForeignKey("ncrs.id"))
    d_step = Column(String, default="D1")  # D1..D8 of 8D methodology
    root_cause = Column(Text, nullable=True)
    corrective_action = Column(Text, nullable=True)
    preventive_action = Column(Text, nullable=True)
    owner = Column(String)
    due_date = Column(DateTime, nullable=True)
    status = Column(String, default="Open")  # Open/In-Progress/Verified/Closed
    effectiveness_verified = Column(String, nullable=True)  # Yes/No/Pending

    ncr = relationship("NCR", back_populates="capas")


class Audit(Base):
    """ISO/IATF/AS/EN/IRIS/NADCAP/FDA compliance audits."""
    __tablename__ = "audits"

    id = Column(Integer, primary_key=True, index=True)
    site_id = Column(Integer, ForeignKey("sites.id"), nullable=True)
    standard = Column(String, nullable=False)  # e.g. IATF 16949, AS9100, NADCAP
    audit_date = Column(DateTime, default=datetime.utcnow)
    result = Column(String, default="Scheduled")  # Scheduled/Passed/Findings/Failed
    findings_count = Column(Integer, default=0)
    findings_closed = Column(Integer, default=0)
    auditor = Column(String, nullable=True)


class CertificationPackage(Base):
    """Certification/Compliance package -- audit-ready bundle for a document/product."""
    __tablename__ = "certification_packages"

    id = Column(Integer, primary_key=True, index=True)
    project_id = Column(Integer, ForeignKey("projects.id"), nullable=True)
    name = Column(String, nullable=False)
    standard = Column(String, nullable=True)
    expiry_date = Column(DateTime, nullable=True)  # drives cert-expiry notifications
    status = Column(String, default="Valid")  # Valid/ExpiringSoon/Expired
    storage_uri = Column(String, nullable=True)


class SPCReading(Base):
    """SPC & quality analytics: control charts, Cp/Cpk, out-of-control alerts."""
    __tablename__ = "spc_readings"

    id = Column(Integer, primary_key=True, index=True)
    operation_id = Column(Integer, ForeignKey("operations.id"), nullable=True)
    characteristic = Column(String, nullable=False)  # e.g. "Bore Diameter"
    measured_value = Column(Float, nullable=False)
    upper_control_limit = Column(Float, nullable=True)
    lower_control_limit = Column(Float, nullable=True)
    cp = Column(Float, nullable=True)
    cpk = Column(Float, nullable=True)
    recorded_at = Column(DateTime, default=datetime.utcnow)
