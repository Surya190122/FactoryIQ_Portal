"""
Seed the SQLite DB with demo data spanning every module, so the API is
immediately explorable via /docs. Run with:  python seed_data.py
"""
from datetime import datetime, timedelta

from app.database import Base, engine, SessionLocal
from app import models  # noqa: F401
from app.models import core, quality, supply_chain, after_sales, collaboration

Base.metadata.drop_all(bind=engine)
Base.metadata.create_all(bind=engine)

db = SessionLocal()

# --- Core: customers, sites, program -> project -> milestones ---
acme = core.CustomerAccount(name="Acme Corp", contact_email="ops@acme.example")
globex = core.CustomerAccount(name="Globex Inc", contact_email="procurement@globex.example")
db.add_all([acme, globex])
db.commit()

site_hyd = core.Site(name="Hyderabad Plant", location="Hyderabad, IN")
site_pune = core.Site(name="Pune Plant", location="Pune, IN")
site_austin = core.Site(name="Austin Plant", location="Austin, US")
db.add_all([site_hyd, site_pune, site_austin])
db.commit()

program1 = core.Program(name="Gen3 Sensor Program", customer_id=acme.id, stage=core.ProgramStage.PRODUCTION, health=core.MilestoneStatus.YELLOW)
program2 = core.Program(name="Edge Gateway NPI", customer_id=globex.id, stage=core.ProgramStage.NPI, health=core.MilestoneStatus.GREEN)
db.add_all([program1, program2])
db.commit()

project1 = core.Project(name="Gen3 Sensor - Rev C", program_id=program1.id, site_id=site_hyd.id, owner="Priya Rao",
                         start_date=datetime.utcnow() - timedelta(days=120))
project2 = core.Project(name="Edge Gateway - EVT", program_id=program2.id, site_id=site_austin.id, owner="Marco Diaz",
                         start_date=datetime.utcnow() - timedelta(days=40))
db.add_all([project1, project2])
db.commit()

m1 = core.Milestone(project_id=project1.id, name="PPAP Submission", planned_date=datetime.utcnow() - timedelta(days=5),
                     actual_date=datetime.utcnow() - timedelta(days=2), status=core.MilestoneStatus.YELLOW,
                     shift_reason="Supplier tooling delay", approver="Priya Rao")
m2 = core.Milestone(project_id=project2.id, name="EVT Build Complete", planned_date=datetime.utcnow() + timedelta(days=10))
db.add_all([m1, m2])
db.commit()

doc1 = core.Document(project_id=project1.id, doc_type="BOM", title="Gen3 Sensor BOM", current_revision="C", is_release_ready=True)
db.add(doc1)
db.commit()
db.add(core.Revision(document_id=doc1.id, revision_label="C", change_description="Updated connector part number", created_by="eng.bob"))
db.commit()

eco1 = core.ECO(project_id=project1.id, eco_number="ECO-1042", description="Switch to lead-free connector", status="Approved", requested_by="eng.bob")
db.add(eco1)
db.commit()

# --- Production: work orders + operations ---
wo1 = core.WorkOrder(project_id=project1.id, site_id=site_hyd.id, part_number="SNS-3000-C", quantity_planned=500,
                      quantity_good=470, quantity_scrap=8, status="In-Process")
db.add(wo1)
db.commit()

op1 = core.Operation(work_order_id=wo1.id, station_name="SMT Line 1", sequence=1,
                      started_at=datetime.utcnow() - timedelta(hours=6), completed_at=datetime.utcnow() - timedelta(hours=5),
                      cycle_time_seconds=42.5, test_result="Pass", yield_pct=98.3)
db.add(op1)
db.commit()

# --- Quality: NCR -> CAPA, audit, cert, SPC ---
ncr1 = quality.NCR(ncr_number="NCR-2201", project_id=project1.id, work_order_id=wo1.id,
                    description="Solder bridge on connector J3", severity="Major", defect_code="SOLDER_BRIDGE",
                    raised_by="qa.carol")
db.add(ncr1)
db.commit()

capa1 = quality.CAPA(ncr_id=ncr1.id, d_step="D4", root_cause="Stencil aperture too large", owner="qa.carol",
                      due_date=datetime.utcnow() + timedelta(days=7))
db.add(capa1)
db.commit()

audit1 = quality.Audit(site_id=site_hyd.id, standard="IATF 16949", audit_date=datetime.utcnow() - timedelta(days=30),
                        result="Findings", findings_count=3, findings_closed=2, auditor="External - TUV")
db.add(audit1)
db.commit()

cert1 = quality.CertificationPackage(project_id=project1.id, name="Gen3 Sensor RoHS Cert", standard="RoHS",
                                      expiry_date=datetime.utcnow() + timedelta(days=20), status="ExpiringSoon")
db.add(cert1)
db.commit()

spc1 = quality.SPCReading(operation_id=op1.id, characteristic="Solder Paste Height", measured_value=0.145,
                           upper_control_limit=0.16, lower_control_limit=0.12, cp=1.33, cpk=1.21)
db.add(spc1)
db.commit()

# --- Supply chain: supplier, PO, inventory, shipment, forecast ---
supplier1 = supply_chain.Supplier(name="Circuit Components Ltd", scorecard_rating=4.2, quality_rating=4.5, delivery_rating=3.9)
db.add(supplier1)
db.commit()

po1 = supply_chain.PurchaseOrder(po_number="PO-8891", supplier_id=supplier1.id, status="Open",
                                  expected_date=datetime.utcnow() - timedelta(days=2), lead_time_days=21)
db.add(po1)
db.commit()

inv1 = supply_chain.InventoryItem(part_number="CONN-J3-LF", lot_number="L2026-034", site_id=site_hyd.id,
                                   purchase_order_id=po1.id, quantity_on_hand=1200, quantity_allocated=1100,
                                   min_threshold=200, max_threshold=5000, obsolescence_status="Active")
db.add(inv1)
db.commit()

ship1 = supply_chain.Shipment(shipment_number="SHP-5567", origin_site_id=site_hyd.id, destination="Acme Corp DC - Chicago",
                               status="CustomsHold", customs_status="Documentation review", carrier="DHL",
                               eta=datetime.utcnow() + timedelta(days=4))
db.add(ship1)
db.commit()

fc1 = supply_chain.Forecast(part_number="SNS-3000-C", period="2026-Q3", forecast_qty=6000, committed_qty=5500,
                             actual_delivered_qty=5100)
db.add(fc1)
db.commit()

# --- After-sales: RMA -> repair, warranty, spare part, EOL ---
rma1 = after_sales.RMA(rma_number="RMA-3311", customer_account_id=acme.id, part_number="SNS-3000-B",
                        reason_code="Intermittent output", status="Received")
db.add(rma1)
db.commit()

repair1 = after_sales.RepairCase(rma_id=rma1.id, diagnosis="Cracked solder joint under thermal stress",
                                  action_taken="Repaired", final_test_result="Pass", status="Shipped",
                                  outbound_tracking_number="1Z999AA10123456784")
db.add(repair1)
db.commit()

warranty1 = after_sales.WarrantyClaim(rma_id=rma1.id, claim_number="WC-771", coverage_status="Covered", approval_status="Approved")
db.add(warranty1)
db.commit()

spare1 = after_sales.SparePartOrder(customer_account_id=globex.id, part_number="GW-PSU-24V", quantity=5,
                                     quote_amount="$1,250", approval_status="Ordered",
                                     eta=datetime.utcnow() + timedelta(days=14))
db.add(spare1)
db.commit()

eol1 = after_sales.EOLNotice(part_number="SNS-3000-A", ltb_date=datetime.utcnow() + timedelta(days=60),
                              replacement_part_number="SNS-3000-C", status="LTBOpen",
                              migration_notes="Form-fit-function compatible; firmware v2.3+ required")
db.add(eol1)
db.commit()

# --- Collaboration ---
thread1 = collaboration.CollaborationThread(project_id=project1.id, title="Connector ECO discussion", created_by="eng.bob")
db.add(thread1)
db.commit()
db.add(collaboration.ThreadMessage(thread_id=thread1.id, author="eng.bob", body="Proposing lead-free connector swap for ECO-1042.", is_approval=None))
db.add(collaboration.ThreadMessage(thread_id=thread1.id, author="qa.carol", body="Approved from a quality standpoint, pending PPAP.", is_approval="Approved"))
db.commit()

kb1 = collaboration.KnowledgeArticle(category="TestProcedure", title="Final Test Procedure - Gen3 Sensor",
                                      body="Step-by-step final electrical test and calibration procedure...",
                                      tags="gen3,test,calibration")
db.add(kb1)
db.commit()

db.close()
print("Seed complete: nexgile_factoryiq.db populated across all modules.")
print("Demo users (send as X-User header): admin, pm.alice, eng.bob, qa.carol, sc.dave, svc.erin, cust.acme, cust.globex")
