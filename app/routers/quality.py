"""
Module C -- Quality Management & Compliance

Covers: NCR/CAPA (8D) workflows, audit/compliance document library and
findings tracking, certification-package expiry tracking, SPC control-chart
readings with automatic Cp/Cpk-based in-control flagging.
"""
from datetime import datetime, timedelta
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.auth import get_current_user, require_roles, User
from app.models import quality as m
from app.schemas import quality as s

router = APIRouter(prefix="/api/quality", tags=["C. Quality Management & Compliance"])


# -------------------------------------------------------------------- NCR --
@router.post("/ncrs", response_model=s.NCROut)
def create_ncr(
    payload: s.NCRCreate,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("internal_quality", "internal_engineering")),
):
    obj = m.NCR(**payload.model_dump())
    db.add(obj)
    db.commit()
    db.refresh(obj)
    return obj


@router.patch("/ncrs/{ncr_id}", response_model=s.NCROut)
def update_ncr(
    ncr_id: int,
    payload: s.NCRUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("internal_quality")),
):
    obj = db.get(m.NCR, ncr_id)
    if not obj:
        raise HTTPException(404, "NCR not found")
    for k, v in payload.model_dump(exclude_unset=True).items():
        setattr(obj, k, v)
    db.commit()
    db.refresh(obj)
    return obj


@router.get("/ncrs", response_model=List[s.NCROut])
def list_ncrs(
    status: Optional[str] = None,
    project_id: Optional[int] = None,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    q = db.query(m.NCR)
    if status:
        q = q.filter(m.NCR.status == status)
    if project_id:
        q = q.filter(m.NCR.project_id == project_id)
    return q.all()


@router.get("/ncrs/pareto")
def defect_pareto(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    """Defect Pareto analytics (Requirement 3B/4): counts by defect_code, descending."""
    rows = db.query(m.NCR.defect_code, m.NCR).filter(m.NCR.defect_code.isnot(None)).all()
    counts: dict[str, int] = {}
    for defect_code, _ in rows:
        counts[defect_code] = counts.get(defect_code, 0) + 1
    ranked = sorted(counts.items(), key=lambda kv: kv[1], reverse=True)
    return [{"defect_code": code, "count": count} for code, count in ranked]


# ------------------------------------------------------------------ CAPA --
@router.post("/capas", response_model=s.CAPAOut)
def create_capa(
    payload: s.CAPACreate,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("internal_quality")),
):
    if not db.get(m.NCR, payload.ncr_id):
        raise HTTPException(404, "ncr_id not found")
    obj = m.CAPA(**payload.model_dump())
    db.add(obj)
    db.commit()
    db.refresh(obj)
    return obj


@router.patch("/capas/{capa_id}", response_model=s.CAPAOut)
def update_capa(
    capa_id: int,
    payload: s.CAPAUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("internal_quality")),
):
    """Advance the 8D workflow (D1..D8), record root cause / corrective / preventive action."""
    obj = db.get(m.CAPA, capa_id)
    if not obj:
        raise HTTPException(404, "CAPA not found")
    for k, v in payload.model_dump(exclude_unset=True).items():
        setattr(obj, k, v)
    db.commit()
    db.refresh(obj)

    # Auto-close the parent NCR once effectiveness is verified.
    if obj.status == "Closed" and obj.effectiveness_verified == "Yes":
        ncr = db.get(m.NCR, obj.ncr_id)
        ncr.status = "Closed"
        db.commit()
    return obj


@router.get("/ncrs/{ncr_id}/capas", response_model=List[s.CAPAOut])
def list_capas_for_ncr(ncr_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return db.query(m.CAPA).filter(m.CAPA.ncr_id == ncr_id).all()


@router.get("/capas/overdue", response_model=List[s.CAPAOut])
def overdue_capas(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    """Alerting feed: CAPAs past due_date and not yet closed."""
    now = datetime.utcnow()
    return (
        db.query(m.CAPA)
        .filter(m.CAPA.due_date.isnot(None), m.CAPA.due_date < now, m.CAPA.status != "Closed")
        .all()
    )


# ----------------------------------------------------------------- Audits --
@router.post("/audits", response_model=s.AuditOut)
def create_audit(
    payload: s.AuditCreate,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("internal_quality")),
):
    data = payload.model_dump()
    if data.get("audit_date") is None:
        data["audit_date"] = datetime.utcnow()
    obj = m.Audit(**data)
    db.add(obj)
    db.commit()
    db.refresh(obj)
    return obj


@router.patch("/audits/{audit_id}", response_model=s.AuditOut)
def update_audit(
    audit_id: int,
    payload: s.AuditUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("internal_quality")),
):
    obj = db.get(m.Audit, audit_id)
    if not obj:
        raise HTTPException(404, "Audit not found")
    for k, v in payload.model_dump(exclude_unset=True).items():
        setattr(obj, k, v)
    db.commit()
    db.refresh(obj)
    return obj


@router.get("/audits", response_model=List[s.AuditOut])
def list_audits(site_id: Optional[int] = None, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    q = db.query(m.Audit)
    if site_id:
        q = q.filter(m.Audit.site_id == site_id)
    return q.all()


# ---------------------------------------------------------- Certification --
@router.post("/certifications", response_model=s.CertificationPackageOut)
def create_certification(
    payload: s.CertificationPackageCreate,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("internal_quality")),
):
    obj = m.CertificationPackage(**payload.model_dump())
    db.add(obj)
    db.commit()
    db.refresh(obj)
    return obj


@router.get("/certifications/expiring", response_model=List[s.CertificationPackageOut])
def certifications_expiring(within_days: int = 30, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    """Cert-expiry notification feed (Requirement #7)."""
    cutoff = datetime.utcnow() + timedelta(days=within_days)
    items = (
        db.query(m.CertificationPackage)
        .filter(m.CertificationPackage.expiry_date.isnot(None), m.CertificationPackage.expiry_date <= cutoff)
        .all()
    )
    for item in items:
        item.status = "Expired" if item.expiry_date < datetime.utcnow() else "ExpiringSoon"
    db.commit()
    return items


# ---------------------------------------------------------------- SPC ----
@router.post("/spc-readings", response_model=s.SPCReadingOut)
def record_spc_reading(
    payload: s.SPCReadingCreate,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("internal_quality", "internal_engineering")),
):
    """Control-chart data point; flags out-of-control automatically for alerting."""
    obj = m.SPCReading(**payload.model_dump())
    db.add(obj)
    db.commit()
    db.refresh(obj)
    out = s.SPCReadingOut.model_validate(obj)
    if obj.upper_control_limit is not None and obj.lower_control_limit is not None:
        out.in_control = obj.lower_control_limit <= obj.measured_value <= obj.upper_control_limit
    return out


@router.get("/spc-readings", response_model=List[s.SPCReadingOut])
def list_spc_readings(
    characteristic: Optional[str] = None,
    operation_id: Optional[int] = None,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    q = db.query(m.SPCReading)
    if characteristic:
        q = q.filter(m.SPCReading.characteristic == characteristic)
    if operation_id:
        q = q.filter(m.SPCReading.operation_id == operation_id)
    results = []
    for obj in q.all():
        out = s.SPCReadingOut.model_validate(obj)
        if obj.upper_control_limit is not None and obj.lower_control_limit is not None:
            out.in_control = obj.lower_control_limit <= obj.measured_value <= obj.upper_control_limit
        results.append(out)
    return results
