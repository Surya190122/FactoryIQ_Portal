"""
Core Data Objects (Portal Vocabulary) -- Section 6 of the spec, left column +
shared entities referenced by every module: Program, Project, Site/Facility,
Customer Account, Work Order, Operation/Station, Milestone, plus
Document/Artifact, Revision, ECO/ECR, Test Plan/Result, Certification package.
"""
import enum
from datetime import datetime

from sqlalchemy import (
    Column, Integer, String, Float, DateTime, ForeignKey, Text, Enum, Boolean
)
from sqlalchemy.orm import relationship

from app.database import Base


class ProgramStage(str, enum.Enum):
    R_AND_D = "R&D"
    NPI = "NPI"
    PRODUCTION = "Production"


class MilestoneStatus(str, enum.Enum):
    GREEN = "Green"
    YELLOW = "Yellow"
    RED = "Red"


class CustomerAccount(Base):
    __tablename__ = "customer_accounts"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False, unique=True)
    contact_email = Column(String)

    programs = relationship("Program", back_populates="customer")


class Site(Base):
    """Site/Facility -- production sites, multi-site visibility."""
    __tablename__ = "sites"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    location = Column(String)


class Program(Base):
    __tablename__ = "programs"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    customer_id = Column(Integer, ForeignKey("customer_accounts.id"))
    stage = Column(Enum(ProgramStage), default=ProgramStage.R_AND_D)
    health = Column(Enum(MilestoneStatus), default=MilestoneStatus.GREEN)  # for exec dashboards

    customer = relationship("CustomerAccount", back_populates="programs")
    projects = relationship("Project", back_populates="program")


class Project(Base):
    __tablename__ = "projects"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    program_id = Column(Integer, ForeignKey("programs.id"))
    site_id = Column(Integer, ForeignKey("sites.id"))
    owner = Column(String)  # named owner, per "owners" requirement
    start_date = Column(DateTime, default=datetime.utcnow)
    target_end_date = Column(DateTime, nullable=True)

    program = relationship("Program", back_populates="projects")
    site = relationship("Site")
    milestones = relationship("Milestone", back_populates="project", cascade="all,delete-orphan")
    work_orders = relationship("WorkOrder", back_populates="project", cascade="all,delete-orphan")


class Milestone(Base):
    """Gantt-style milestone with plan vs actual + shift reasons (Requirement 3A)."""
    __tablename__ = "milestones"

    id = Column(Integer, primary_key=True, index=True)
    project_id = Column(Integer, ForeignKey("projects.id"))
    name = Column(String, nullable=False)
    planned_date = Column(DateTime, nullable=False)
    actual_date = Column(DateTime, nullable=True)
    status = Column(Enum(MilestoneStatus), default=MilestoneStatus.GREEN)
    shift_reason = Column(String, nullable=True)  # required if actual != planned
    approver = Column(String, nullable=True)  # sign-off / approval workflow

    project = relationship("Project", back_populates="milestones")


class WorkOrder(Base):
    """Work Order -- production tracking unit (Requirement 3B production visibility)."""
    __tablename__ = "work_orders"

    id = Column(Integer, primary_key=True, index=True)
    project_id = Column(Integer, ForeignKey("projects.id"))
    site_id = Column(Integer, ForeignKey("sites.id"))
    part_number = Column(String, nullable=False)
    quantity_planned = Column(Integer, default=0)
    quantity_good = Column(Integer, default=0)
    quantity_scrap = Column(Integer, default=0)
    status = Column(String, default="Planned")  # Planned/Released/In-Process/Complete
    created_at = Column(DateTime, default=datetime.utcnow)

    project = relationship("Project", back_populates="work_orders")
    site = relationship("Site")
    operations = relationship("Operation", back_populates="work_order", cascade="all,delete-orphan")


class Operation(Base):
    """Operation/Station -- WIP location + line/shift performance."""
    __tablename__ = "operations"

    id = Column(Integer, primary_key=True, index=True)
    work_order_id = Column(Integer, ForeignKey("work_orders.id"))
    station_name = Column(String, nullable=False)
    sequence = Column(Integer, default=0)
    started_at = Column(DateTime, nullable=True)
    completed_at = Column(DateTime, nullable=True)
    cycle_time_seconds = Column(Float, nullable=True)
    test_result = Column(String, nullable=True)  # Pass/Fail/N/A
    yield_pct = Column(Float, nullable=True)

    work_order = relationship("WorkOrder", back_populates="operations")


class Document(Base):
    """Document/Artifact with Revision history -- BOM/drawings/specs/ECO live here."""
    __tablename__ = "documents"

    id = Column(Integer, primary_key=True, index=True)
    project_id = Column(Integer, ForeignKey("projects.id"), nullable=True)
    doc_type = Column(String, nullable=False)  # BOM, Drawing, Spec, TestPlan, CertPackage...
    title = Column(String, nullable=False)
    current_revision = Column(String, default="A")
    is_release_ready = Column(Boolean, default=False)
    storage_uri = Column(String, nullable=True)  # pointer to blob storage

    revisions = relationship("Revision", back_populates="document", cascade="all,delete-orphan")


class Revision(Base):
    __tablename__ = "revisions"

    id = Column(Integer, primary_key=True, index=True)
    document_id = Column(Integer, ForeignKey("documents.id"))
    revision_label = Column(String, nullable=False)
    change_description = Column(Text)
    created_by = Column(String)
    created_at = Column(DateTime, default=datetime.utcnow)

    document = relationship("Document", back_populates="revisions")


class ECO(Base):
    """Engineering Change Order/Request."""
    __tablename__ = "ecos"

    id = Column(Integer, primary_key=True, index=True)
    project_id = Column(Integer, ForeignKey("projects.id"))
    eco_number = Column(String, nullable=False, unique=True)
    description = Column(Text)
    status = Column(String, default="Draft")  # Draft/In-Review/Approved/Implemented
    requested_by = Column(String)
    created_at = Column(DateTime, default=datetime.utcnow)
