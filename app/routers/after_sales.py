"""
Module E -- After-Sales Service (RMA/Repair/Warranty/Spare Parts)

Covers: self-service RMA intake with reason codes, repair-case diagnostics
and outbound tracking, warranty coverage/claims workflow, spare-part
catalog/quote/order tracking, and EOL/last-time-buy notices.
"""
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.auth import get_current_user, require_roles, customer_scope_filter, User
from app.models import after_sales as m
from app.schemas import after_sales as s

router = APIRouter(prefix="/api/after-sales", tags=["E. After-Sales Service"])


# ----------------------------------------------------------------- RMA ---
@router.post("/rmas", response_model=s.RMAOut)
def create_rma(
    payload: s.RMACreate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """Self-service RMA intake -- customers can raise their own, scoped to their account."""
    scope = customer_scope_filter(user)
    if scope is not None and payload.customer_account_id != scope:
        raise HTTPException(403, "Customers may only raise RMAs for their own account")
    obj = m.RMA(**payload.model_dump())
    db.add(obj)
    db.commit()
    db.refresh(obj)
    return obj


@router.patch("/rmas/{rma_id}", response_model=s.RMAOut)
def update_rma_status(
    rma_id: int,
    payload: s.RMAUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("internal_after_sales")),
):
    obj = db.get(m.RMA, rma_id)
    if not obj:
        raise HTTPException(404, "RMA not found")
    for k, v in payload.model_dump(exclude_unset=True).items():
        setattr(obj, k, v)
    db.commit()
    db.refresh(obj)
    return obj


@router.get("/rmas", response_model=List[s.RMAOut])
def list_rmas(status: Optional[str] = None, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    q = db.query(m.RMA)
    scope = customer_scope_filter(user)
    if scope is not None:
        q = q.filter(m.RMA.customer_account_id == scope)
    if status:
        q = q.filter(m.RMA.status == status)
    return q.all()


# ------------------------------------------------------------ Repair Case --
@router.post("/repair-cases", response_model=s.RepairCaseOut)
def create_repair_case(
    payload: s.RepairCaseCreate,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("internal_after_sales")),
):
    if not db.get(m.RMA, payload.rma_id):
        raise HTTPException(404, "rma_id not found")
    obj = m.RepairCase(**payload.model_dump())
    db.add(obj)
    db.commit()
    db.refresh(obj)
    return obj


@router.patch("/repair-cases/{case_id}", response_model=s.RepairCaseOut)
def update_repair_case(
    case_id: int,
    payload: s.RepairCaseUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("internal_after_sales")),
):
    obj = db.get(m.RepairCase, case_id)
    if not obj:
        raise HTTPException(404, "Repair case not found")
    for k, v in payload.model_dump(exclude_unset=True).items():
        setattr(obj, k, v)
    db.commit()
    db.refresh(obj)
    return obj


@router.get("/rmas/{rma_id}/repair-cases", response_model=List[s.RepairCaseOut])
def list_repair_cases_for_rma(rma_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return db.query(m.RepairCase).filter(m.RepairCase.rma_id == rma_id).all()


# ------------------------------------------------------------ Warranty ---
@router.post("/warranty-claims", response_model=s.WarrantyClaimOut)
def create_warranty_claim(
    payload: s.WarrantyClaimCreate,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("internal_after_sales")),
):
    obj = m.WarrantyClaim(**payload.model_dump())
    db.add(obj)
    db.commit()
    db.refresh(obj)
    return obj


@router.patch("/warranty-claims/{claim_id}", response_model=s.WarrantyClaimOut)
def update_warranty_claim(
    claim_id: int,
    payload: s.WarrantyClaimUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("internal_after_sales")),
):
    obj = db.get(m.WarrantyClaim, claim_id)
    if not obj:
        raise HTTPException(404, "Warranty claim not found")
    for k, v in payload.model_dump(exclude_unset=True).items():
        setattr(obj, k, v)
    db.commit()
    db.refresh(obj)
    return obj


@router.get("/warranty-claims", response_model=List[s.WarrantyClaimOut])
def list_warranty_claims(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return db.query(m.WarrantyClaim).all()


# --------------------------------------------------------- Spare Parts ---
@router.post("/spare-parts", response_model=s.SparePartOrderOut)
def create_spare_part_order(
    payload: s.SparePartOrderCreate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    scope = customer_scope_filter(user)
    if scope is not None and payload.customer_account_id != scope:
        raise HTTPException(403, "Customers may only order for their own account")
    obj = m.SparePartOrder(**payload.model_dump())
    db.add(obj)
    db.commit()
    db.refresh(obj)
    return obj


@router.patch("/spare-parts/{order_id}", response_model=s.SparePartOrderOut)
def update_spare_part_order(
    order_id: int,
    payload: s.SparePartOrderUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("internal_after_sales")),
):
    obj = db.get(m.SparePartOrder, order_id)
    if not obj:
        raise HTTPException(404, "Spare part order not found")
    for k, v in payload.model_dump(exclude_unset=True).items():
        setattr(obj, k, v)
    db.commit()
    db.refresh(obj)
    return obj


@router.get("/spare-parts", response_model=List[s.SparePartOrderOut])
def list_spare_part_orders(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    q = db.query(m.SparePartOrder)
    scope = customer_scope_filter(user)
    if scope is not None:
        q = q.filter(m.SparePartOrder.customer_account_id == scope)
    return q.all()


# ------------------------------------------------------------------ EOL --
@router.post("/eol-notices", response_model=s.EOLNoticeOut)
def create_eol_notice(
    payload: s.EOLNoticeCreate,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("internal_after_sales", "internal_supply_chain")),
):
    obj = m.EOLNotice(**payload.model_dump())
    db.add(obj)
    db.commit()
    db.refresh(obj)
    return obj


@router.get("/eol-notices", response_model=List[s.EOLNoticeOut])
def list_eol_notices(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return db.query(m.EOLNotice).all()
