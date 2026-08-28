from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict


class ORMBase(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class RMACreate(BaseModel):
    rma_number: str
    customer_account_id: int
    part_number: str
    reason_code: str


class RMAUpdate(BaseModel):
    status: Optional[str] = None


class RMAOut(ORMBase):
    id: int
    rma_number: str
    customer_account_id: int
    part_number: str
    reason_code: str
    status: str
    created_at: datetime


class RepairCaseCreate(BaseModel):
    rma_id: int
    diagnosis: Optional[str] = None


class RepairCaseUpdate(BaseModel):
    diagnosis: Optional[str] = None
    action_taken: Optional[str] = None
    final_test_result: Optional[str] = None
    status: Optional[str] = None
    outbound_tracking_number: Optional[str] = None


class RepairCaseOut(ORMBase):
    id: int
    rma_id: int
    diagnosis: Optional[str] = None
    action_taken: Optional[str] = None
    final_test_result: Optional[str] = None
    status: str
    outbound_tracking_number: Optional[str] = None


class WarrantyClaimCreate(BaseModel):
    rma_id: Optional[int] = None
    claim_number: str
    notes: Optional[str] = None


class WarrantyClaimUpdate(BaseModel):
    coverage_status: Optional[str] = None
    approval_status: Optional[str] = None
    notes: Optional[str] = None


class WarrantyClaimOut(ORMBase):
    id: int
    rma_id: Optional[int] = None
    claim_number: str
    coverage_status: str
    approval_status: str
    notes: Optional[str] = None


class SparePartOrderCreate(BaseModel):
    customer_account_id: int
    part_number: str
    quantity: int = 1
    quote_amount: Optional[str] = None


class SparePartOrderUpdate(BaseModel):
    approval_status: Optional[str] = None
    eta: Optional[datetime] = None


class SparePartOrderOut(ORMBase):
    id: int
    customer_account_id: int
    part_number: str
    quantity: int
    quote_amount: Optional[str] = None
    approval_status: str
    eta: Optional[datetime] = None


class EOLNoticeCreate(BaseModel):
    part_number: str
    ltb_date: Optional[datetime] = None
    replacement_part_number: Optional[str] = None
    migration_notes: Optional[str] = None


class EOLNoticeUpdate(BaseModel):
    status: Optional[str] = None
    migration_notes: Optional[str] = None


class EOLNoticeOut(ORMBase):
    id: int
    part_number: str
    ltb_date: Optional[datetime] = None
    replacement_part_number: Optional[str] = None
    migration_notes: Optional[str] = None
    status: str
