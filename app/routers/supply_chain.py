"""
Module D -- Supply Chain & Materials Visibility

Covers: PO/supplier tracking with scorecards, global inventory with
allocated vs available + low-stock alerts, shipment/logistics tracking
with customs status, and forecast/ETA-accuracy tracking.
"""
from datetime import datetime
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.auth import get_current_user, require_roles, User
from app.models import supply_chain as m
from app.schemas import supply_chain as s

router = APIRouter(prefix="/api/supply-chain", tags=["D. Supply Chain & Materials Visibility"])


# --------------------------------------------------------------- Supplier --
@router.post("/suppliers", response_model=s.SupplierOut)
def create_supplier(
    payload: s.SupplierCreate,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("internal_supply_chain")),
):
    obj = m.Supplier(**payload.model_dump())
    db.add(obj)
    db.commit()
    db.refresh(obj)
    return obj


@router.get("/suppliers", response_model=List[s.SupplierOut])
def list_suppliers(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return db.query(m.Supplier).all()


# ----------------------------------------------------------- Purchase Order
@router.post("/purchase-orders", response_model=s.PurchaseOrderOut)
def create_po(
    payload: s.PurchaseOrderCreate,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("internal_supply_chain")),
):
    if not db.get(m.Supplier, payload.supplier_id):
        raise HTTPException(404, "supplier_id not found")
    obj = m.PurchaseOrder(**payload.model_dump())
    db.add(obj)
    db.commit()
    db.refresh(obj)
    return obj


@router.patch("/purchase-orders/{po_id}", response_model=s.PurchaseOrderOut)
def update_po(
    po_id: int,
    payload: s.PurchaseOrderUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("internal_supply_chain")),
):
    obj = db.get(m.PurchaseOrder, po_id)
    if not obj:
        raise HTTPException(404, "PO not found")
    for k, v in payload.model_dump(exclude_unset=True).items():
        setattr(obj, k, v)
    db.commit()
    db.refresh(obj)
    return obj


@router.get("/purchase-orders", response_model=List[s.PurchaseOrderOut])
def list_pos(status: Optional[str] = None, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    q = db.query(m.PurchaseOrder)
    if status:
        q = q.filter(m.PurchaseOrder.status == status)
    return q.all()


# -------------------------------------------------------------- Inventory --
@router.post("/inventory", response_model=s.InventoryItemOut)
def create_inventory_item(
    payload: s.InventoryItemCreate,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("internal_supply_chain")),
):
    data = payload.model_dump()
    data["is_consignment"] = int(data["is_consignment"])
    obj = m.InventoryItem(**data)
    db.add(obj)
    db.commit()
    db.refresh(obj)
    out = s.InventoryItemOut.model_validate(obj)
    out.quantity_available = obj.quantity_on_hand - obj.quantity_allocated
    return out


@router.patch("/inventory/{item_id}", response_model=s.InventoryItemOut)
def update_inventory_item(
    item_id: int,
    payload: s.InventoryItemUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("internal_supply_chain")),
):
    obj = db.get(m.InventoryItem, item_id)
    if not obj:
        raise HTTPException(404, "Inventory item not found")
    for k, v in payload.model_dump(exclude_unset=True).items():
        setattr(obj, k, v)
    db.commit()
    db.refresh(obj)
    out = s.InventoryItemOut.model_validate(obj)
    out.quantity_available = obj.quantity_on_hand - obj.quantity_allocated
    return out


@router.get("/inventory", response_model=List[s.InventoryItemOut])
def list_inventory(
    site_id: Optional[int] = None,
    part_number: Optional[str] = None,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    q = db.query(m.InventoryItem)
    if site_id:
        q = q.filter(m.InventoryItem.site_id == site_id)
    if part_number:
        q = q.filter(m.InventoryItem.part_number == part_number)
    results = []
    for obj in q.all():
        out = s.InventoryItemOut.model_validate(obj)
        out.quantity_available = obj.quantity_on_hand - obj.quantity_allocated
        results.append(out)
    return results


@router.get("/inventory/low-stock", response_model=List[s.InventoryItemOut])
def low_stock_alerts(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    """Stock alerting feed: items at/below min_threshold."""
    items = db.query(m.InventoryItem).filter(m.InventoryItem.min_threshold.isnot(None)).all()
    results = []
    for obj in items:
        available = obj.quantity_on_hand - obj.quantity_allocated
        if available <= obj.min_threshold:
            out = s.InventoryItemOut.model_validate(obj)
            out.quantity_available = available
            results.append(out)
    return results


# --------------------------------------------------------------- Shipment --
@router.post("/shipments", response_model=s.ShipmentOut)
def create_shipment(
    payload: s.ShipmentCreate,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("internal_supply_chain")),
):
    obj = m.Shipment(**payload.model_dump())
    db.add(obj)
    db.commit()
    db.refresh(obj)
    return obj


@router.patch("/shipments/{shipment_id}", response_model=s.ShipmentOut)
def update_shipment(
    shipment_id: int,
    payload: s.ShipmentUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("internal_supply_chain")),
):
    obj = db.get(m.Shipment, shipment_id)
    if not obj:
        raise HTTPException(404, "Shipment not found")
    for k, v in payload.model_dump(exclude_unset=True).items():
        setattr(obj, k, v)
    db.commit()
    db.refresh(obj)
    return obj


@router.get("/shipments", response_model=List[s.ShipmentOut])
def list_shipments(status: Optional[str] = None, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    q = db.query(m.Shipment)
    if status:
        q = q.filter(m.Shipment.status == status)
    return q.all()


# --------------------------------------------------------------- Forecast --
@router.post("/forecasts", response_model=s.ForecastOut)
def create_forecast(
    payload: s.ForecastCreate,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("internal_supply_chain")),
):
    obj = m.Forecast(**payload.model_dump())
    db.add(obj)
    db.commit()
    db.refresh(obj)
    return obj


@router.patch("/forecasts/{forecast_id}", response_model=s.ForecastOut)
def update_forecast_actuals(
    forecast_id: int,
    payload: s.ForecastUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("internal_supply_chain")),
):
    obj = db.get(m.Forecast, forecast_id)
    if not obj:
        raise HTTPException(404, "Forecast not found")
    for k, v in payload.model_dump(exclude_unset=True).items():
        setattr(obj, k, v)
    db.commit()
    db.refresh(obj)
    return obj


@router.get("/forecasts/eta-accuracy")
def eta_accuracy(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    """Delivery/ETA accuracy: actual vs committed qty, as % across all forecasts."""
    rows = db.query(m.Forecast).filter(m.Forecast.actual_delivered_qty.isnot(None)).all()
    report = []
    for r in rows:
        accuracy = round((r.actual_delivered_qty / r.committed_qty) * 100, 1) if r.committed_qty else None
        report.append(
            {
                "part_number": r.part_number,
                "period": r.period,
                "committed_qty": r.committed_qty,
                "actual_delivered_qty": r.actual_delivered_qty,
                "accuracy_pct": accuracy,
            }
        )
    return report
