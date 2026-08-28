"""
Module A -- Program/Project Tracking (R&D -> NPI -> Production)

Covers: portfolio/program/project assignment with health, Gantt-style
milestones with plan vs actual + shift reasons, sign-off/approval on
milestones, BOM/drawings/specs/ECO/ECR document tracking with revisions,
requirements traceability via documents, and role-based/customer-scoped
visibility.
"""
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.auth import get_current_user, require_roles, customer_scope_filter, User
from app.models import core as m
from app.schemas import core as s

router = APIRouter(prefix="/api/program-tracking", tags=["A. Program/Project Tracking"])


# ---------------------------------------------------------------- setup ---
@router.post("/customers", response_model=s.CustomerAccountOut)
def create_customer(
    payload: s.CustomerAccountCreate,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("internal_program_mgmt")),
):
    obj = m.CustomerAccount(**payload.model_dump())
    db.add(obj)
    db.commit()
    db.refresh(obj)
    return obj


@router.post("/sites", response_model=s.SiteOut)
def create_site(
    payload: s.SiteCreate,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("internal_program_mgmt")),
):
    obj = m.Site(**payload.model_dump())
    db.add(obj)
    db.commit()
    db.refresh(obj)
    return obj


@router.get("/sites", response_model=List[s.SiteOut])
def list_sites(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return db.query(m.Site).all()


# -------------------------------------------------------------- programs --
@router.post("/programs", response_model=s.ProgramOut)
def create_program(
    payload: s.ProgramCreate,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("internal_program_mgmt")),
):
    if not db.get(m.CustomerAccount, payload.customer_id):
        raise HTTPException(404, "customer_id not found")
    obj = m.Program(**payload.model_dump())
    db.add(obj)
    db.commit()
    db.refresh(obj)
    return obj


@router.get("/programs", response_model=List[s.ProgramOut])
def list_programs(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    """Portfolio view. Customer users are segregated to their own account (Req #7)."""
    q = db.query(m.Program)
    scope = customer_scope_filter(user)
    if scope is not None:
        q = q.filter(m.Program.customer_id == scope)
    return q.all()


@router.get("/programs/{program_id}", response_model=s.ProgramOut)
def get_program(program_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    obj = db.get(m.Program, program_id)
    if not obj:
        raise HTTPException(404, "Program not found")
    scope = customer_scope_filter(user)
    if scope is not None and obj.customer_id != scope:
        raise HTTPException(403, "Not permitted to view this program")
    return obj


# -------------------------------------------------------------- projects --
@router.post("/projects", response_model=s.ProjectOut)
def create_project(
    payload: s.ProjectCreate,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("internal_program_mgmt", "internal_engineering")),
):
    if not db.get(m.Program, payload.program_id):
        raise HTTPException(404, "program_id not found")
    if not db.get(m.Site, payload.site_id):
        raise HTTPException(404, "site_id not found")
    data = payload.model_dump()
    obj = m.Project(**{k: v for k, v in data.items() if v is not None})
    db.add(obj)
    db.commit()
    db.refresh(obj)
    return obj


@router.get("/projects", response_model=List[s.ProjectOut])
def list_projects(
    program_id: Optional[int] = None,
    site_id: Optional[int] = None,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    q = db.query(m.Project)
    scope = customer_scope_filter(user)
    if scope is not None:
        q = q.join(m.Program).filter(m.Program.customer_id == scope)
        if user.site_ids:
            q = q.filter(m.Project.site_id.in_(user.site_ids))
    if program_id:
        q = q.filter(m.Project.program_id == program_id)
    if site_id:
        q = q.filter(m.Project.site_id == site_id)
    return q.all()


# ------------------------------------------------------------ milestones --
@router.post("/milestones", response_model=s.MilestoneOut)
def create_milestone(
    payload: s.MilestoneCreate,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("internal_program_mgmt", "internal_engineering")),
):
    if not db.get(m.Project, payload.project_id):
        raise HTTPException(404, "project_id not found")
    obj = m.Milestone(**payload.model_dump())
    db.add(obj)
    db.commit()
    db.refresh(obj)
    return obj


@router.patch("/milestones/{milestone_id}", response_model=s.MilestoneOut)
def update_milestone(
    milestone_id: int,
    payload: s.MilestoneUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("internal_program_mgmt", "internal_engineering")),
):
    """Update actual date/status; requires shift_reason if actual != planned (approval workflow)."""
    obj = db.get(m.Milestone, milestone_id)
    if not obj:
        raise HTTPException(404, "Milestone not found")
    data = payload.model_dump(exclude_unset=True)
    if "actual_date" in data and data["actual_date"] and data["actual_date"] != obj.planned_date:
        if not data.get("shift_reason") and not obj.shift_reason:
            raise HTTPException(400, "shift_reason is required when actual_date differs from planned_date")
    for k, v in data.items():
        setattr(obj, k, v)
    db.commit()
    db.refresh(obj)
    return obj


@router.get("/projects/{project_id}/milestones", response_model=List[s.MilestoneOut])
def list_milestones(project_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return db.query(m.Milestone).filter(m.Milestone.project_id == project_id).all()


# ------------------------------------------------------------- documents --
@router.post("/documents", response_model=s.DocumentOut)
def create_document(
    payload: s.DocumentCreate,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("internal_engineering", "internal_program_mgmt")),
):
    obj = m.Document(**payload.model_dump())
    db.add(obj)
    db.commit()
    db.refresh(obj)
    return obj


@router.post("/documents/{document_id}/revisions", response_model=s.RevisionOut)
def add_revision(
    document_id: int,
    payload: s.RevisionCreate,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("internal_engineering")),
):
    doc = db.get(m.Document, document_id)
    if not doc:
        raise HTTPException(404, "Document not found")
    rev = m.Revision(**payload.model_dump())
    db.add(rev)
    doc.current_revision = payload.revision_label
    db.commit()
    db.refresh(rev)
    return rev


@router.get("/documents", response_model=List[s.DocumentOut])
def list_documents(
    project_id: Optional[int] = None,
    release_ready_only: bool = False,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """Bulk download / release-ready document sets (Requirement #7)."""
    q = db.query(m.Document)
    if project_id:
        q = q.filter(m.Document.project_id == project_id)
    if release_ready_only:
        q = q.filter(m.Document.is_release_ready.is_(True))
    return q.all()


@router.post("/documents/{document_id}/mark-release-ready", response_model=s.DocumentOut)
def mark_release_ready(
    document_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("internal_engineering", "internal_quality")),
):
    doc = db.get(m.Document, document_id)
    if not doc:
        raise HTTPException(404, "Document not found")
    doc.is_release_ready = True
    db.commit()
    db.refresh(doc)
    return doc


# ------------------------------------------------------------------ ECOs --
@router.post("/ecos", response_model=s.ECOOut)
def create_eco(
    payload: s.ECOCreate,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("internal_engineering")),
):
    obj = m.ECO(**payload.model_dump())
    db.add(obj)
    db.commit()
    db.refresh(obj)
    return obj


@router.patch("/ecos/{eco_id}/status", response_model=s.ECOOut)
def update_eco_status(
    eco_id: int,
    status: str,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("internal_engineering")),
):
    obj = db.get(m.ECO, eco_id)
    if not obj:
        raise HTTPException(404, "ECO not found")
    obj.status = status
    db.commit()
    db.refresh(obj)
    return obj


@router.get("/ecos", response_model=List[s.ECOOut])
def list_ecos(project_id: Optional[int] = None, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    q = db.query(m.ECO)
    if project_id:
        q = q.filter(m.ECO.project_id == project_id)
    return q.all()
