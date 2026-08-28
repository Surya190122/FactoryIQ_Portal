"""
Section 4 -- Analytics, Reporting & Customer Experience

Cross-module executive/customer dashboards, delivery & quality risk flags,
and self-serve exports. Reads from every other module's tables to build
composite views rather than owning its own data.
"""
from datetime import datetime, timedelta
from typing import Optional

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.auth import get_current_user, customer_scope_filter, User
from app.models import core as core_m
from app.models import quality as q_m
from app.models import supply_chain as sc_m
from app.models import after_sales as as_m

router = APIRouter(prefix="/api/analytics", tags=["4. Analytics, Reporting & Customer Experience"])


@router.get("/executive-dashboard")
def executive_dashboard(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    """Portfolio health, on-time delivery, quality trends, capacity, service KPIs -- one call."""
    scope = customer_scope_filter(user)

    programs_q = db.query(core_m.Program)
    if scope is not None:
        programs_q = programs_q.filter(core_m.Program.customer_id == scope)
    programs = programs_q.all()

    health_breakdown = {"Green": 0, "Yellow": 0, "Red": 0}
    for p in programs:
        health_breakdown[p.health.value] += 1

    milestones = db.query(core_m.Milestone).all()
    on_time = sum(1 for mi in milestones if mi.actual_date and mi.actual_date <= mi.planned_date)
    completed = sum(1 for mi in milestones if mi.actual_date is not None)
    on_time_delivery_pct = round((on_time / completed) * 100, 1) if completed else None

    open_ncrs = db.query(q_m.NCR).filter(q_m.NCR.status != "Closed").count()
    open_capas = db.query(q_m.CAPA).filter(q_m.CAPA.status != "Closed").count()

    open_rmas = db.query(as_m.RMA).filter(as_m.RMA.status != "Closed").count()

    return {
        "portfolio_health": health_breakdown,
        "program_count": len(programs),
        "on_time_milestone_delivery_pct": on_time_delivery_pct,
        "open_ncrs": open_ncrs,
        "open_capas": open_capas,
        "open_rmas": open_rmas,
    }


@router.get("/customer-dashboard/{customer_account_id}")
def customer_dashboard(
    customer_account_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """Configurable customer view: their programs, project status, shipments, documents."""
    scope = customer_scope_filter(user)
    if scope is not None and scope != customer_account_id:
        from fastapi import HTTPException
        raise HTTPException(403, "Not permitted to view another customer's dashboard")

    programs = db.query(core_m.Program).filter(core_m.Program.customer_id == customer_account_id).all()
    program_ids = [p.id for p in programs]
    projects = db.query(core_m.Project).filter(core_m.Project.program_id.in_(program_ids)).all() if program_ids else []
    project_ids = [pr.id for pr in projects]

    documents = (
        db.query(core_m.Document).filter(core_m.Document.project_id.in_(project_ids)).all() if project_ids else []
    )
    rmas = db.query(as_m.RMA).filter(as_m.RMA.customer_account_id == customer_account_id).all()
    spare_orders = db.query(as_m.SparePartOrder).filter(as_m.SparePartOrder.customer_account_id == customer_account_id).all()

    return {
        "customer_account_id": customer_account_id,
        "programs": [{"id": p.id, "name": p.name, "stage": p.stage.value, "health": p.health.value} for p in programs],
        "project_count": len(projects),
        "document_count": len(documents),
        "release_ready_documents": sum(1 for d in documents if d.is_release_ready),
        "open_rmas": sum(1 for r in rmas if r.status != "Closed"),
        "open_spare_part_orders": sum(1 for o in spare_orders if o.approval_status != "Delivered"),
    }


@router.get("/risk-flags")
def risk_flags(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    """
    Predictive-insights-style (functional/rule-based) risk indicators:
    delivery risk, quality risk, supply disruption -- derived from current data,
    not a trained model.
    """
    now = datetime.utcnow()

    # Delivery risk: milestones not yet actual'd, planned date already passed.
    at_risk_milestones = (
        db.query(core_m.Milestone)
        .filter(core_m.Milestone.actual_date.is_(None), core_m.Milestone.planned_date < now)
        .all()
    )

    # Quality risk: NCRs marked Critical/Major and still open.
    quality_risk_ncrs = (
        db.query(q_m.NCR)
        .filter(q_m.NCR.status != "Closed", q_m.NCR.severity.in_(["Major", "Critical"]))
        .all()
    )

    # Supply disruption: shipments on customs hold, or POs past expected_date and still open.
    held_shipments = db.query(sc_m.Shipment).filter(sc_m.Shipment.status == "CustomsHold").all()
    late_pos = (
        db.query(sc_m.PurchaseOrder)
        .filter(sc_m.PurchaseOrder.expected_date < now, sc_m.PurchaseOrder.status.notin_(["Received", "Closed"]))
        .all()
    )

    return {
        "delivery_risk": [
            {"milestone_id": mi.id, "project_id": mi.project_id, "name": mi.name, "planned_date": mi.planned_date}
            for mi in at_risk_milestones
        ],
        "quality_risk": [
            {"ncr_id": n.id, "ncr_number": n.ncr_number, "severity": n.severity, "description": n.description}
            for n in quality_risk_ncrs
        ],
        "supply_disruption_risk": {
            "shipments_on_customs_hold": [{"id": sh.id, "shipment_number": sh.shipment_number} for sh in held_shipments],
            "late_purchase_orders": [{"id": po.id, "po_number": po.po_number, "expected_date": po.expected_date} for po in late_pos],
        },
    }
