from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict


class ORMBase(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class SupplierCreate(BaseModel):
    name: str
    scorecard_rating: Optional[float] = None
    quality_rating: Optional[float] = None
    delivery_rating: Optional[float] = None


class SupplierOut(ORMBase):
    id: int
    name: str
    scorecard_rating: Optional[float] = None
    quality_rating: Optional[float] = None
    delivery_rating: Optional[float] = None


class PurchaseOrderCreate(BaseModel):
    po_number: str
    supplier_id: int
    expected_date: Optional[datetime] = None
    lead_time_days: Optional[int] = None


class PurchaseOrderUpdate(BaseModel):
    status: Optional[str] = None
    expected_date: Optional[datetime] = None


class PurchaseOrderOut(ORMBase):
    id: int
    po_number: str
    supplier_id: int
    status: str
    expected_date: Optional[datetime] = None
    lead_time_days: Optional[int] = None


class InventoryItemCreate(BaseModel):
    part_number: str
    lot_number: Optional[str] = None
    site_id: Optional[int] = None
    purchase_order_id: Optional[int] = None
    quantity_on_hand: int = 0
    quantity_allocated: int = 0
    is_consignment: bool = False
    min_threshold: Optional[int] = None
    max_threshold: Optional[int] = None


class InventoryItemUpdate(BaseModel):
    quantity_on_hand: Optional[int] = None
    quantity_allocated: Optional[int] = None
    obsolescence_status: Optional[str] = None


class InventoryItemOut(ORMBase):
    id: int
    part_number: str
    lot_number: Optional[str] = None
    site_id: Optional[int] = None
    purchase_order_id: Optional[int] = None
    quantity_on_hand: int
    quantity_allocated: int
    is_consignment: int
    min_threshold: Optional[int] = None
    max_threshold: Optional[int] = None
    obsolescence_status: str
    quantity_available: Optional[int] = None  # computed


class ShipmentCreate(BaseModel):
    shipment_number: str
    origin_site_id: Optional[int] = None
    destination: Optional[str] = None
    eta: Optional[datetime] = None
    carrier: Optional[str] = None


class ShipmentUpdate(BaseModel):
    status: Optional[str] = None
    customs_status: Optional[str] = None
    eta: Optional[datetime] = None


class ShipmentOut(ORMBase):
    id: int
    shipment_number: str
    origin_site_id: Optional[int] = None
    destination: Optional[str] = None
    status: str
    customs_status: Optional[str] = None
    eta: Optional[datetime] = None
    carrier: Optional[str] = None


class ForecastCreate(BaseModel):
    part_number: str
    period: str
    forecast_qty: int = 0
    committed_qty: int = 0
    notes: Optional[str] = None


class ForecastUpdate(BaseModel):
    actual_delivered_qty: Optional[int] = None


class ForecastOut(ORMBase):
    id: int
    part_number: str
    period: str
    forecast_qty: int
    committed_qty: int
    actual_delivered_qty: Optional[int] = None
    notes: Optional[str] = None
