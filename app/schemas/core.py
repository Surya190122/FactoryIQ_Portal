from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict

from app.models.core import ProgramStage, MilestoneStatus


class ORMBase(BaseModel):
    model_config = ConfigDict(from_attributes=True)


# ---- Customer Account ----
class CustomerAccountCreate(BaseModel):
    name: str
    contact_email: Optional[str] = None


class CustomerAccountOut(ORMBase):
    id: int
    name: str
    contact_email: Optional[str] = None


# ---- Site ----
class SiteCreate(BaseModel):
    name: str
    location: Optional[str] = None


class SiteOut(ORMBase):
    id: int
    name: str
    location: Optional[str] = None


# ---- Program ----
class ProgramCreate(BaseModel):
    name: str
    customer_id: int
    stage: ProgramStage = ProgramStage.R_AND_D
    health: MilestoneStatus = MilestoneStatus.GREEN


class ProgramOut(ORMBase):
    id: int
    name: str
    customer_id: int
    stage: ProgramStage
    health: MilestoneStatus


# ---- Project ----
class ProjectCreate(BaseModel):
    name: str
    program_id: int
    site_id: int
    owner: Optional[str] = None
    start_date: Optional[datetime] = None
    target_end_date: Optional[datetime] = None


class ProjectOut(ORMBase):
    id: int
    name: str
    program_id: int
    site_id: int
    owner: Optional[str] = None
    start_date: datetime
    target_end_date: Optional[datetime] = None


# ---- Milestone ----
class MilestoneCreate(BaseModel):
    project_id: int
    name: str
    planned_date: datetime
    actual_date: Optional[datetime] = None
    status: MilestoneStatus = MilestoneStatus.GREEN
    shift_reason: Optional[str] = None
    approver: Optional[str] = None


class MilestoneUpdate(BaseModel):
    actual_date: Optional[datetime] = None
    status: Optional[MilestoneStatus] = None
    shift_reason: Optional[str] = None
    approver: Optional[str] = None


class MilestoneOut(ORMBase):
    id: int
    project_id: int
    name: str
    planned_date: datetime
    actual_date: Optional[datetime] = None
    status: MilestoneStatus
    shift_reason: Optional[str] = None
    approver: Optional[str] = None


# ---- Work Order ----
class WorkOrderCreate(BaseModel):
    project_id: int
    site_id: int
    part_number: str
    quantity_planned: int = 0


class WorkOrderUpdate(BaseModel):
    quantity_good: Optional[int] = None
    quantity_scrap: Optional[int] = None
    status: Optional[str] = None


class WorkOrderOut(ORMBase):
    id: int
    project_id: int
    site_id: int
    part_number: str
    quantity_planned: int
    quantity_good: int
    quantity_scrap: int
    status: str
    created_at: datetime


# ---- Operation ----
class OperationCreate(BaseModel):
    work_order_id: int
    station_name: str
    sequence: int = 0


class OperationUpdate(BaseModel):
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    cycle_time_seconds: Optional[float] = None
    test_result: Optional[str] = None
    yield_pct: Optional[float] = None


class OperationOut(ORMBase):
    id: int
    work_order_id: int
    station_name: str
    sequence: int
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    cycle_time_seconds: Optional[float] = None
    test_result: Optional[str] = None
    yield_pct: Optional[float] = None


# ---- Document / Revision / ECO ----
class DocumentCreate(BaseModel):
    project_id: Optional[int] = None
    doc_type: str
    title: str
    storage_uri: Optional[str] = None


class DocumentOut(ORMBase):
    id: int
    project_id: Optional[int] = None
    doc_type: str
    title: str
    current_revision: str
    is_release_ready: bool
    storage_uri: Optional[str] = None


class RevisionCreate(BaseModel):
    document_id: int
    revision_label: str
    change_description: Optional[str] = None
    created_by: str


class RevisionOut(ORMBase):
    id: int
    document_id: int
    revision_label: str
    change_description: Optional[str] = None
    created_by: str
    created_at: datetime


class ECOCreate(BaseModel):
    project_id: int
    eco_number: str
    description: Optional[str] = None
    requested_by: str


class ECOOut(ORMBase):
    id: int
    project_id: int
    eco_number: str
    description: Optional[str] = None
    status: str
    requested_by: str
    created_at: datetime
