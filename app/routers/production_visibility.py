"""
Module B -- Production Visibility (Multi-site)

Covers: real-time production dashboards (WIP, output vs plan, yield, rework,
line performance), work order / operation station tracking, and defect
Pareto feed (via NCR defect_code, see quality module).
"""
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.auth import get_current_user, require_roles, customer_scope_filter, User
from app.models import core as m
from app.schemas import core as s

router = APIRouter(prefix="/api/production", tags=["B. Production Visibility"])


@router.post("/work-orders", response_model=s.WorkOrderOut)
def create_work_order(
    payload: s.WorkOrderCreate,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("internal_engineering", "internal_program_mgmt")),
):
    if not db.get(m.Project, payload.project_id):
        raise HTTPException(404, "project_id not found")
    if not db.get(m.Site, payload.site_id):
        raise HTTPException(404, "site_id not found")
    obj = m.WorkOrder(**payload.model_dump())
    db.add(obj)
    db.commit()
    db.refresh(obj)
    return obj


@router.patch("/work-orders/{wo_id}", response_model=s.WorkOrderOut)
def update_work_order(
    wo_id: int,
    payload: s.WorkOrderUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("internal_engineering")),
):
    obj = db.get(m.WorkOrder, wo_id)
    if not obj:
        raise HTTPException(404, "Work order not found")
    for k, v in payload.model_dump(exclude_unset=True).items():
        setattr(obj, k, v)
    db.commit()
    db.refresh(obj)
    return obj


@router.get("/work-orders", response_model=List[s.WorkOrderOut])
def list_work_orders(
    site_id: Optional[int] = None,
    project_id: Optional[int] = None,
    status: Optional[str] = None,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """Multi-site WIP view. Customer users are scoped to their permitted sites."""
    q = db.query(m.WorkOrder)
    if user.role == "customer" and user.site_ids:
        q = q.filter(m.WorkOrder.site_id.in_(user.site_ids))
    if site_id:
        q = q.filter(m.WorkOrder.site_id == site_id)
    if project_id:
        q = q.filter(m.WorkOrder.project_id == project_id)
    if status:
        q = q.filter(m.WorkOrder.status == status)
    return q.all()


@router.get("/work-orders/{wo_id}/yield")
def work_order_yield(wo_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    """Computed yield %, quick KPI for the executive/customer dashboards."""
    wo = db.get(m.WorkOrder, wo_id)
    if not wo:
        raise HTTPException(404, "Work order not found")
    total = wo.quantity_good + wo.quantity_scrap
    yield_pct = round((wo.quantity_good / total) * 100, 2) if total else None
    return {
        "work_order_id": wo.id,
        "part_number": wo.part_number,
        "quantity_planned": wo.quantity_planned,
        "quantity_good": wo.quantity_good,
        "quantity_scrap": wo.quantity_scrap,
        "yield_pct": yield_pct,
    }


# ------------------------------------------------------------- operations --
@router.post("/operations", response_model=s.OperationOut)
def create_operation(
    payload: s.OperationCreate,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("internal_engineering")),
):
    if not db.get(m.WorkOrder, payload.work_order_id):
        raise HTTPException(404, "work_order_id not found")
    obj = m.Operation(**payload.model_dump())
    db.add(obj)
    db.commit()
    db.refresh(obj)
    return obj


@router.patch("/operations/{operation_id}", response_model=s.OperationOut)
def update_operation(
    operation_id: int,
    payload: s.OperationUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("internal_engineering")),
):
    """Log station timestamps, test results (Pass/Fail), cycle time, yield."""
    obj = db.get(m.Operation, operation_id)
    if not obj:
        raise HTTPException(404, "Operation not found")
    for k, v in payload.model_dump(exclude_unset=True).items():
        setattr(obj, k, v)
    db.commit()
    db.refresh(obj)
    return obj


@router.get("/work-orders/{wo_id}/operations", response_model=List[s.OperationOut])
def list_operations(wo_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    """WIP location / station drill-down for a given work order."""
    return db.query(m.Operation).filter(m.Operation.work_order_id == wo_id).order_by(m.Operation.sequence).all()
