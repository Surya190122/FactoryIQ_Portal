# Nexgile-FactoryIQ Manufacturing Excellence Portal — Backend

A working Python backend implementing the functional spec as **independent, self-contained modules**,
one FastAPI router per module, sharing a common core data layer.

Tested end-to-end: server boots, seed data loads, every module's endpoints return real data,
role-based access control blocks the right things, and customer data segregation is enforced.

## Architecture

```
app/
  database.py          SQLAlchemy engine/session (SQLite by default)
  auth.py               Role-based access control (demo header-based auth)
  main.py               FastAPI app, wires up all routers

  models/
    core.py             Shared vocabulary: Program, Project, Site, CustomerAccount,
                         WorkOrder, Operation, Milestone, Document/Revision, ECO
    quality.py           Module C data: NCR, CAPA, Audit, CertificationPackage, SPCReading
    supply_chain.py       Module D data: Supplier, PurchaseOrder, InventoryItem, Shipment, Forecast
    after_sales.py        Module E data: RMA, RepairCase, WarrantyClaim, SparePartOrder, EOLNotice
    collaboration.py      Module F data: CollaborationThread, ThreadMessage, KnowledgeArticle

  schemas/               Pydantic request/response models, one file per module (mirrors models/)

  routers/
    program_tracking.py         Module A — Program/Project Tracking (R&D → NPI → Production)
    production_visibility.py     Module B — Production Visibility (multi-site)
    quality.py                    Module C — Quality Management & Compliance
    supply_chain.py                Module D — Supply Chain & Materials Visibility
    after_sales.py                  Module E — After-Sales Service (RMA/Repair/Warranty/Spares)
    collaboration.py                 Module F — Collaboration, Documents & Knowledge
    analytics.py                      Section 4 — Analytics, Reporting & Customer Experience
                                       (reads across every other module; owns no tables of its own)

seed_data.py             Populates demo data across every module
requirements.txt
```

Each module is a **separate router file with its own models/schemas** — you can lift any one
module out (e.g. just `quality.py`) into another service without touching the others, since
they only share the core vocabulary (Program/Project/Site/etc.) via foreign keys.

## Setup

```bash
pip install -r requirements.txt
python seed_data.py          # creates nexgile_factoryiq.db with demo data across all modules
uvicorn app.main:app --reload
```

Open **http://127.0.0.1:8000/docs** for interactive Swagger UI covering all modules.

To use a real database, just change `SQLALCHEMY_DATABASE_URL` in `app/database.py` to a
Postgres/MySQL DSN — the schema is DB-agnostic (SQLAlchemy ORM).

## Authentication (demo)

This is a **swappable placeholder**, not production auth. Every request needs an `X-User` header:

| X-User        | Role                      | Scope                                  |
|---------------|---------------------------|-----------------------------------------|
| `admin`       | admin                      | sees everything                         |
| `pm.alice`    | internal_program_mgmt     | internal, all accounts                  |
| `eng.bob`     | internal_engineering      | internal, all accounts                  |
| `qa.carol`    | internal_quality          | internal, all accounts                  |
| `sc.dave`     | internal_supply_chain     | internal, all accounts                  |
| `svc.erin`    | internal_after_sales      | internal, all accounts                  |
| `cust.acme`   | customer                   | **only** Acme Corp's programs/RMAs/etc. |
| `cust.globex` | customer                   | **only** Globex Inc's programs/etc.     |

Example:
```bash
curl -H "X-User: pm.alice" http://127.0.0.1:8000/api/program-tracking/programs
```

To go to production, swap `get_current_user` in `app/auth.py` for real OAuth2/JWT/SSO
verification — every router's RBAC and customer-scoping logic stays the same.

## What each module actually does (mapped to the spec)

**A. Program/Project Tracking** — `/api/program-tracking`
Programs → Projects → Gantt-style Milestones (plan vs actual, required shift reason, approver
sign-off), Documents with Revision history, ECO/ECR tracking, release-ready document bundles.

**B. Production Visibility** — `/api/production`
Work Orders (planned/good/scrap qty) across multi-site, Operations/stations with cycle time,
test result, yield; `/work-orders/{id}/yield` gives a quick KPI for dashboards.

**C. Quality Management & Compliance** — `/api/quality`
NCR → CAPA (8D steps D1–D8) with auto-close on verified effectiveness, defect Pareto endpoint,
overdue-CAPA alert feed, Audits (ISO/IATF/AS/NADCAP-style) with findings tracking, Certification
packages with expiry alerting, SPC readings with automatic in-control flagging (Cp/Cpk fields
included for control-chart consumers).

**D. Supply Chain & Materials Visibility** — `/api/supply-chain`
Suppliers with scorecards, Purchase Orders, Inventory (on-hand/allocated/available, low-stock
alert endpoint, consignment flag, obsolescence status), Shipments (customs status, ETA),
Forecasts with an ETA/delivery-accuracy report.

**E. After-Sales Service** — `/api/after-sales`
Self-service RMA intake (customer-scoped — a customer can only file/view their own), Repair
Cases (diagnosis → final test → outbound tracking), Warranty Claims (coverage/approval),
Spare Part Orders (quote → approval → delivery), EOL Notices (last-time-buy + migration notes).

**F. Collaboration, Documents & Knowledge** — `/api/collaboration`
Project-scoped discussion threads with attachment pointers and approval markers, a searchable
Knowledge Base (processes, capabilities, test procedures, FAQs, contacts).

**Section 4. Analytics, Reporting & Customer Experience** — `/api/analytics`
- `GET /executive-dashboard` — portfolio health, on-time delivery %, open NCR/CAPA/RMA counts
- `GET /customer-dashboard/{customer_account_id}` — the configurable customer-facing view
- `GET /risk-flags` — rule-based (not ML) delivery/quality/supply-disruption risk indicators,
  built from live data: overdue milestones, open major/critical NCRs, shipments on customs
  hold, late POs. This is the "predictive insights (functional)" requirement implemented as
  transparent rules rather than a trained model — swap in a real model behind the same
  endpoint shape later if needed.

## Notes on scope / what's simplified for a working demo

- **Auth** is a header-based stand-in for OAuth2/JWT/SSO — swap `app/auth.py` only.
- **File/document storage** is a `storage_uri` string field — point it at S3/blob storage in
  production; the API doesn't handle binary uploads itself.
- **Notifications** (Requirement #7: event-triggered alerts) are exposed as pull-based endpoints
  (`/capas/overdue`, `/certifications/expiring`, `/inventory/low-stock`, `/risk-flags`) rather
  than push (email/webhook) — wire a scheduler (Celery beat/cron) to poll these and push
  notifications from there.
- **Global search** (Requirement #7) is implemented for the Knowledge module as a working example
  (`GET /api/collaboration/knowledge?q=...`); extending it across all modules is a matter of
  adding the same `ILIKE`/full-text filter to each router — left as straightforward follow-up
  since it's repetitive rather than architecturally interesting.
- **Bulk download packages** (audit/compliance bundles) — `GET /api/program-tracking/documents?release_ready_only=true`
  gives you the release-ready set to zip; actual zipping/bundling is a thin wrapper you can add
  once real file storage is wired in.
