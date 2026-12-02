import inspect

import frappe
from frappe.tests import IntegrationTestCase
from frappe.utils import cint, flt

DEMO_WAREHOUSES = [
    "Raw Material Store - SMI",
    "Bought-Out Parts Store - SMI",
    "Consumables - SMI",
    "Work In Progress - SMI",
    "Finished Goods - SMI",
    "Spares - SMI",
    "Scrap - SMI",
    "Kovai Laser Job Work - SMI",
]

DEMO_ITEMS = [
    "FG-RW-01",
    "FG-SP-01",
    "FG-HP-01",
    "FG-CV-01",
    "FG-DR-01",
    "FG-PP-01",
    "FG-BM-01",
    "SFG-SP-LASER",
    "RM-SS304-SH-2MM",
    "RM-SS304-SH-3MM",
    "RM-SS304-PIPE-50",
    "RM-SS304-ANG-50",
    "RM-MS-CH-100",
    "BO-MOT-5HP",
    "BO-GB-01",
    "BO-BRG-6206",
    "BO-PUMP-2HP",
    "BO-BELT-01",
    "CONS-WELD-SS",
    "CONS-ARGON",
    "CONS-DISC",
    "CONS-POLISH",
    "SCRAP-SS304",
    "SV-INSTALL",
    "SV-AMC",
    "SV-VISIT",
    "SV-LASER",
]

DEMO_BOM_ITEMS = ["SFG-SP-LASER", "FG-SP-01", "FG-RW-01", "FG-CV-01"]

DEMO_CUSTOMERS = [
    "Sri Murugan Sago Factory",
    "Lakshmi Starch & Sago Mills",
    "Annai Javvarisi Industries",
    "Kaveri Tapioca Products",
    "Sakthi Sago Works",
]

DEMO_SUPPLIERS = [
    "Salem Stainless Steel Traders",
    "Coimbatore Motors & Drives",
    "Kovai Laser Cutting Works",
    "Rasipuram Hardware & Consumables",
]

REQUIRED_SIDEBAR_LINKS = (
    "Customer",
    "Sales Order",
    "Work Order",
    "Warranty Claim",
    "S M Industries Owner",
)

EXPECTED_OWNER_CARDS = {
    "Open Sales Orders",
    "Pending Receivables",
    "Machines in Production",
    "Open Service Calls",
    "Open Leads",
}


class TestCustSmErp(IntegrationTestCase):
    def setUp(self):
        super().setUp()
        self._created_leads = []

    def tearDown(self):
        for lead_name in self._created_leads:
            if frappe.db.exists("Lead", lead_name):
                frappe.delete_doc("Lead", lead_name, force=1, ignore_permissions=True)
        frappe.db.rollback()
        super().tearDown()

    def test_company_and_master_data(self):
        self.assertTrue(frappe.db.exists("Company", "S M Industries"))
        company = frappe.get_doc("Company", "S M Industries")
        self.assertEqual(company.abbr, "SMI")
        self.assertEqual(company.default_currency, "INR")
        self.assertTrue((company.gstin or "").startswith("33"), "Company GSTIN must start with 33")
        self.assertEqual(len(company.gstin), 15)

        self.assertTrue(frappe.db.exists("Letter Head", "S M Industries"))

        self.assertEqual(len(DEMO_WAREHOUSES), 8)
        for warehouse in DEMO_WAREHOUSES:
            self.assertTrue(
                frappe.db.exists("Warehouse", warehouse),
                f"Expected demo warehouse missing: {warehouse}",
            )
            self.assertEqual(frappe.db.get_value("Warehouse", warehouse, "company"), "S M Industries")

        self.assertEqual(len(DEMO_ITEMS), 27)
        fg_items = []
        for item_code in DEMO_ITEMS:
            self.assertTrue(frappe.db.exists("Item", item_code), f"Expected item missing: {item_code}")
            if item_code.startswith("FG-"):
                fg_items.append(item_code)
                has_serial_no, note = frappe.db.get_value(
                    "Item", item_code, ["has_serial_no", "custom_hsn_and_price_notes"]
                )
                self.assertEqual(cint(has_serial_no), 1, f"Expected has_serial_no=1 on {item_code}")
                self.assertIn(
                    "verify with ca",
                    (note or "").lower(),
                    f"Expected 'verify with ca' note on {item_code}",
                )
        self.assertEqual(len(fg_items), 7)
        self.assertEqual(frappe.db.get_value("Item", "RM-SS304-SH-3MM", "purchase_uom"), "Sheet")

        test_items = frappe.get_all("Item", filters={"name": ["like", "%_Test%"]}, pluck="name")
        self.assertEqual(test_items, [], f"Zero _Test items should exist, found: {test_items}")

        submitted_boms = frappe.get_all(
            "BOM",
            filters={"company": "S M Industries", "docstatus": 1},
            fields=["name", "item", "rm_cost_as_per", "operating_cost"],
        )
        bom_by_item = {row.item: row for row in submitted_boms}
        for bom_item in DEMO_BOM_ITEMS:
            self.assertIn(bom_item, bom_by_item, f"Expected submitted BOM for {bom_item}")
            self.assertEqual(
                bom_by_item[bom_item].rm_cost_as_per,
                "Valuation Rate",
                f"Expected Valuation Rate costing on BOM for {bom_item}",
            )
            bom_doc = frappe.get_doc("BOM", bom_by_item[bom_item].name)
            self.assertGreater(
                len(bom_doc.secondary_items),
                0,
                f"Expected secondary_items (Scrap) on BOM for {bom_item}",
            )
        self.assertGreaterEqual(len(submitted_boms), 4)
        self.assertGreater(flt(bom_by_item["FG-SP-01"].operating_cost), 0)
        self.assertGreater(flt(bom_by_item["FG-RW-01"].operating_cost), 0)

        operations = frappe.get_all("Operation", fields=["name", "workstation"])
        self.assertGreaterEqual(len(operations), 6)
        op_workstations = {op.name: op.workstation for op in operations}
        self.assertIn("Assembly", op_workstations)
        for op in operations:
            self.assertTrue(op.workstation, f"Expected workstation set on Operation {op.name}")

        self.assertEqual(len(DEMO_CUSTOMERS), 5)
        for customer in DEMO_CUSTOMERS:
            self.assertTrue(frappe.db.exists("Customer", customer), f"Expected customer missing: {customer}")
            self.assertFalse(
                frappe.db.exists("Customer", f"{customer} - 1"),
                f"Duplicate customer '{customer} - 1' should not exist",
            )
            cust_gstin = frappe.db.get_value("Customer", customer, "gstin") or ""
            self.assertTrue(cust_gstin.startswith("33"), f"Expected TN GSTIN for {customer}")
            self.assertEqual(len(cust_gstin), 15)

        self.assertEqual(len(DEMO_SUPPLIERS), 4)
        for supplier in DEMO_SUPPLIERS:
            self.assertTrue(frappe.db.exists("Supplier", supplier), f"Expected supplier missing: {supplier}")
            sup_gstin = frappe.db.get_value("Supplier", supplier, "gstin") or ""
            self.assertTrue(sup_gstin.startswith("33"), f"Expected TN GSTIN for {supplier}")
            self.assertEqual(len(sup_gstin), 15)

    def test_payment_terms_dock_sidebar_and_dashboard(self):
        from frappe.desk.doctype.dashboard.dashboard import get_permitted_cards, get_permitted_charts

        self.assertTrue(frappe.db.exists("Payment Terms Template", "Machinery Standard"))
        ptt = frappe.get_doc("Payment Terms Template", "Machinery Standard")
        self.assertEqual([flt(row.invoice_portion) for row in ptt.terms], [40.0, 50.0, 10.0])

        self.assertTrue(frappe.db.exists("Dock", "cust_sm_erp"))
        dock = frappe.get_doc("Dock", "cust_sm_erp")
        expected_dock_sidebars = [
            "S M Industries",
            "SM Selling",
            "SM Buying",
            "SM Stock",
            "SM Manufacturing",
            "SM Accounts",
            "SM Projects",
            "SM Service",
            "SM Setup",
        ]
        self.assertEqual([row.link_to for row in dock.items if not row.hidden], expected_dock_sidebars)

        all_sidebar_links = set()
        for sb_name in expected_dock_sidebars:
            self.assertTrue(frappe.db.exists("Sidebar", sb_name), f"Expected Sidebar '{sb_name}'")
            sb = frappe.get_doc("Sidebar", sb_name)
            self.assertEqual(sb.app, "cust_sm_erp")
            for row in sb.items:
                if row.link_to:
                    all_sidebar_links.add(row.link_to)
                self.assertTrue(row.icon, f"Missing icon on '{row.label}' in Sidebar '{sb_name}'")

        for link_to in REQUIRED_SIDEBAR_LINKS:
            self.assertIn(link_to, all_sidebar_links, f"Expected '{link_to}' in cust_sm_erp Sidebars")

        self.assertTrue(frappe.db.exists("Dashboard", "S M Industries Owner"))
        cards = get_permitted_cards("S M Industries Owner")
        charts = get_permitted_charts("S M Industries Owner")
        self.assertEqual(len(cards), 5)
        self.assertEqual({card.card for card in cards}, EXPECTED_OWNER_CARDS)
        self.assertGreaterEqual(len(charts), 1)
        for chart in charts:
            self.assertTrue(chart.get("chart"))

    def test_demo_transactions_and_user(self):
        user_email = "sekar@smindustries-demo.in"
        self.assertTrue(frappe.db.exists("User", user_email))
        self.assertEqual(cint(frappe.db.get_value("User", user_email, "enabled")), 1)
        user_meta = frappe.get_meta("User")
        if user_meta.has_field("default_workspace"):
            self.assertEqual(frappe.db.get_value("User", user_email, "default_workspace"), "S M Industries")
        if user_meta.has_field("default_app"):
            self.assertEqual(frappe.db.get_value("User", user_email, "default_app"), "cust_sm_erp")

        self.assertTrue(frappe.db.exists("Sales Order", {"customer": "Sri Murugan Sago Factory", "docstatus": 1}))
        self.assertTrue(
            frappe.db.exists(
                "Delivery Note",
                {"customer": "Sri Murugan Sago Factory", "docstatus": 1, "ewaybill": ["!=", ""]},
            )
        )
        proj_name = frappe.db.get_value(
            "Project", {"project_name": "Sri Murugan Sago Factory - 25 TPD Line Installation"}, "name"
        )
        self.assertTrue(proj_name)
        self.assertEqual(frappe.db.count("Task", {"project": proj_name}), 4)
        self.assertTrue(frappe.db.exists("Warranty Claim", {"customer": "Sri Murugan Sago Factory", "status": "Closed"}))
        self.assertTrue(frappe.db.exists("Maintenance Visit", {"customer": "Sri Murugan Sago Factory", "docstatus": 1}))
        self.assertTrue(frappe.db.exists("Maintenance Schedule", {"customer": "Sri Murugan Sago Factory", "docstatus": 1}))

        so2_name = frappe.db.get_value("Sales Order", {"customer": "Lakshmi Starch & Sago Mills", "docstatus": 1}, "name")
        self.assertTrue(so2_name)
        self.assertTrue(
            frappe.db.exists("Work Order", {"sales_order": so2_name, "docstatus": 1, "status": "In Process"})
        )
        self.assertTrue(frappe.db.exists("Production Plan", {"company": "S M Industries", "docstatus": 1}))
        self.assertTrue(
            frappe.db.exists(
                "Sales Invoice",
                {"customer": "Annai Javvarisi Industries", "docstatus": 1, "outstanding_amount": [">", 0]},
            )
        )
        self.assertTrue(
            frappe.db.exists("Warranty Claim", {"customer": "Annai Javvarisi Industries", "status": "Open"})
        )
        self.assertGreater(
            flt(frappe.db.get_value("Bin", {"item_code": "SCRAP-SS304", "warehouse": "Scrap - SMI"}, "actual_qty")),
            0,
        )
        self.assertEqual(
            frappe.db.count("Note", {"title": "IndiaMART CRM Lead Integration - Setup"}),
            1,
            "Expected exactly 1 Note for IndiaMART CRM Lead Integration - Setup",
        )

        # Project billing & GST B2B verification
        sinv1 = "SINV-26-00001"
        sinv2 = "SINV-26-00002"
        for sinv_name in (sinv1, sinv2):
            self.assertTrue(frappe.db.exists("Sales Invoice", sinv_name), f"Expected {sinv_name} to exist")
            gst_category, gstin = frappe.db.get_value(
                "Sales Invoice", sinv_name, ["gst_category", "billing_address_gstin"]
            )
            self.assertEqual(gst_category, "Registered Regular", f"Expected Registered Regular on {sinv_name}")
            self.assertTrue(gstin and len(gstin) == 15, f"Expected valid billing_address_gstin on {sinv_name}")

        self.assertEqual(frappe.db.get_value("Sales Invoice", sinv1, "project"), proj_name)
        self.assertGreater(flt(frappe.db.get_value("Project", proj_name, "total_billed_amount")), 0)
        self.assertEqual(
            frappe.db.get_value("Sales Invoice", sinv1, "payment_terms_template"),
            "Machinery Standard",
        )
        murugan_pe_terms = {
            flt(r.paid_amount, 2): frappe.db.get_value(
                "Payment Entry Reference", {"parent": r.name}, "payment_term"
            )
            for r in frappe.get_all(
                "Payment Entry",
                filters={"party": "Sri Murugan Sago Factory", "docstatus": 1},
                fields=["name", "paid_amount"],
            )
        }
        self.assertEqual(murugan_pe_terms.get(920400.0), "40% Advance with Order")
        self.assertEqual(murugan_pe_terms.get(1150500.0), "50% Before Dispatch")
        self.assertEqual(murugan_pe_terms.get(230100.0), "10% After Installation")

        from frappe.desk.query_report import run as run_report

        gst_overview = run_report(
            "GST Sales Register",
            filters={
                "company": "S M Industries",
                "date_range": ["2026-01-01", "2026-12-31"],
                "summary_by": "Overview",
            },
            ignore_prepared_report=True,
        )
        overview_map = {
            r["description"]: r
            for r in gst_overview.get("result", [])
            if isinstance(r, dict) and r.get("description")
        }
        self.assertGreaterEqual(overview_map.get("B2B Regular", {}).get("no_of_records", 0), 2)
        self.assertEqual(overview_map.get("B2C (Large)", {}).get("no_of_records", 0), 0)
        self.assertEqual(overview_map.get("B2C (Others)", {}).get("no_of_records", 0), 0)

        gst_items = run_report(
            "GST Sales Register",
            filters={
                "company": "S M Industries",
                "date_range": ["2026-01-01", "2026-12-31"],
                "summary_by": "Summary by Item",
            },
            ignore_prepared_report=True,
        )
        gst_item_rows = [r for r in gst_items.get("result", []) if isinstance(r, dict)]
        self.assertGreater(len(gst_item_rows), 0)
        self.assertEqual(
            [r for r in gst_item_rows if r.get("gst_category") == "Unregistered"],
            [],
            "GST Sales Register should have zero Unregistered rows",
        )

        stock_balance = run_report(
            "Stock Balance",
            filters={
                "company": "S M Industries",
                "from_date": "2026-01-01",
                "to_date": "2026-12-31",
            },
            ignore_prepared_report=True,
        )
        sb_rows = [r for r in stock_balance.get("result", []) if isinstance(r, dict)]
        self.assertGreater(len(sb_rows), 0, "Expected Stock Balance report to return > 0 rows")

    def test_indiamart_push_lead(self):
        from cust_sm_erp.indiamart import push_lead, sync_indiamart_leads

        self.assertTrue(frappe.db.exists("DocType", "IndiaMART Settings"))
        settings = frappe.get_single("IndiaMART Settings")
        self.assertEqual(cint(settings.enabled), 1)
        self.assertIn("cust_sm_erp.indiamart.push_lead", settings.webhook_url or "")

        sync_res = sync_indiamart_leads()
        self.assertIn(sync_res.get("status"), ("not_configured", "ok", "disabled"))

        payload = {
            "SENDER_NAME": "Test Sago Buyer",
            "SENDER_COMPANY": "Test Sago Mills Pvt Ltd",
            "SENDER_MOBILE": "9842001122",
            "SENDER_EMAIL": "testbuyer@example.in",
            "SENDER_CITY": "Salem",
            "SENDER_STATE": "Tamil Nadu",
            "QUERY_PRODUCT_NAME": "Tapioca Skin Peeler Machine",
            "QUERY_MESSAGE": "Need quotation for 1 unit FG-SP-01 delivered to Salem.",
        }

        sig = inspect.signature(push_lead)
        params = sig.parameters
        if any(p.kind == inspect.Parameter.VAR_KEYWORD for p in params.values()) or "SENDER_NAME" in params:
            res = push_lead(**payload)
        elif "sender_name" in params:
            res = push_lead(
                sender_name=payload["SENDER_NAME"],
                sender_company=payload["SENDER_COMPANY"],
                sender_mobile=payload["SENDER_MOBILE"],
                sender_email=payload["SENDER_EMAIL"],
                sender_city=payload["SENDER_CITY"],
                sender_state=payload["SENDER_STATE"],
                query_product_name=payload["QUERY_PRODUCT_NAME"],
                query_message=payload["QUERY_MESSAGE"],
            )
        else:
            res = push_lead(payload)

        lead_name = None
        if isinstance(res, dict):
            lead_name = res.get("lead") or res.get("lead_name") or res.get("name")
        elif isinstance(res, str):
            lead_name = res
        elif hasattr(res, "name"):
            lead_name = res.name

        if not lead_name:
            lead_name = frappe.db.get_value(
                "Lead", {"company_name": "Test Sago Mills Pvt Ltd"}, "name", order_by="creation desc"
            )

        self.assertTrue(lead_name, "Expected push_lead to create a Lead")
        self._created_leads.append(lead_name)

        lead = frappe.get_doc("Lead", lead_name)
        self.assertEqual(lead.utm_source, "IndiaMART")

    def test_quotation_print_format_renders(self):
        pf_name = "SM Industries Quotation"
        self.assertTrue(frappe.db.exists("Print Format", pf_name))

        qtn_name = "SAL-QTN-2026-00001"
        if not frappe.db.exists("Quotation", qtn_name):
            qtn_name = frappe.db.get_value(
                "Quotation",
                {"company": "S M Industries", "docstatus": 1},
                "name",
                order_by="creation asc",
            )
        self.assertTrue(qtn_name, "Expected a submitted Quotation for S M Industries")

        html = frappe.get_print("Quotation", qtn_name, print_format=pf_name)
        self.assertIn("S M INDUSTRIES", html)
        self.assertIn(qtn_name, html)
