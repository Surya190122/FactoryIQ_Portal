from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict


class ORMBase(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class NCRCreate(BaseModel):
    ncr_number: str
    project_id: Optional[int] = None
    work_order_id: Optional[int] = None
    description: str
    severity: str = "Minor"
    defect_code: Optional[str] = None
    raised_by: str


class NCRUpdate(BaseModel):
    status: Optional[str] = None
    severity: Optional[str] = None


class NCROut(ORMBase):
    id: int
    ncr_number: str
    project_id: Optional[int] = None
    work_order_id: Optional[int] = None
    description: str
    severity: str
    status: str
    defect_code: Optional[str] = None
    raised_by: str
    created_at: datetime


class CAPACreate(BaseModel):
    ncr_id: int
    d_step: str = "D1"
    root_cause: Optional[str] = None
    corrective_action: Optional[str] = None
    preventive_action: Optional[str] = None
    owner: str
    due_date: Optional[datetime] = None


class CAPAUpdate(BaseModel):
    d_step: Optional[str] = None
    root_cause: Optional[str] = None
    corrective_action: Optional[str] = None
    preventive_action: Optional[str] = None
    status: Optional[str] = None
    effectiveness_verified: Optional[str] = None


class CAPAOut(ORMBase):
    id: int
    ncr_id: int
    d_step: str
    root_cause: Optional[str] = None
    corrective_action: Optional[str] = None
    preventive_action: Optional[str] = None
    owner: str
    due_date: Optional[datetime] = None
    status: str
    effectiveness_verified: Optional[str] = None


class AuditCreate(BaseModel):
    site_id: Optional[int] = None
    standard: str
    audit_date: Optional[datetime] = None
    auditor: Optional[str] = None


class AuditUpdate(BaseModel):
    result: Optional[str] = None
    findings_count: Optional[int] = None
    findings_closed: Optional[int] = None


class AuditOut(ORMBase):
    id: int
    site_id: Optional[int] = None
    standard: str
    audit_date: datetime
    result: str
    findings_count: int
    findings_closed: int
    auditor: Optional[str] = None


class CertificationPackageCreate(BaseModel):
    project_id: Optional[int] = None
    name: str
    standard: Optional[str] = None
    expiry_date: Optional[datetime] = None
    storage_uri: Optional[str] = None


class CertificationPackageOut(ORMBase):
    id: int
    project_id: Optional[int] = None
    name: str
    standard: Optional[str] = None
    expiry_date: Optional[datetime] = None
    status: str
    storage_uri: Optional[str] = None


class SPCReadingCreate(BaseModel):
    operation_id: Optional[int] = None
    characteristic: str
    measured_value: float
    upper_control_limit: Optional[float] = None
    lower_control_limit: Optional[float] = None


class SPCReadingOut(ORMBase):
    id: int
    operation_id: Optional[int] = None
    characteristic: str
    measured_value: float
    upper_control_limit: Optional[float] = None
    lower_control_limit: Optional[float] = None
    cp: Optional[float] = None
    cpk: Optional[float] = None
    recorded_at: datetime
    in_control: Optional[bool] = None  # computed, not stored
