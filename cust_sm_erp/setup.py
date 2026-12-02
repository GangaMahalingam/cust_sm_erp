"""Idempotent setup and migration hooks for S M Industries (cust_sm_erp)."""

import json

import frappe
from frappe.utils import cint, flt

COMPANY = "S M Industries"
COMPANY_ABBR = "SMI"
COMPANY_GSTIN = "33AABCS4829M1Z4"
FISCAL_YEAR = "2026-2027"
LETTER_HEAD_NAME = "S M Industries"

WAREHOUSES = (
	"Raw Material Store",
	"Bought-Out Parts Store",
	"Consumables",
	"Work In Progress",
	"Finished Goods",
	"Spares",
	"Scrap",
	"Kovai Laser Job Work",
)

UOMS = ("Kg", "Nos", "Meter", "Set", "Sheet")

ITEM_GROUPS = (
	"Sago Machinery",
	"SS Raw Material",
	"Bought-Out",
	"Consumables",
	"Services",
	"Scrap",
	"Sub Assemblies",
)

WORKSTATIONS = (
	("Cutting", 350, 250, 100),
	("Bending/Rolling", 400, 280, 120),
	("Welding", 450, 320, 130),
	("Assembly", 400, 320, 80),
	("Polishing", 350, 250, 100),
	("Testing", 300, 220, 80),
)

WOC_ACCOUNT_MAP = {
	"Wages": f"Salary - {COMPANY_ABBR}",
	"Electricity": f"Utility Expenses - {COMPANY_ABBR}",
	"Rent": f"Office Rent - {COMPANY_ABBR}",
	"Consumables": f"Expenses Included In Valuation - {COMPANY_ABBR}",
}

HSN_NOTES_MAP = {
	"FG-RW-01": "HSN 8438 / 843880 (food-processing machinery) — VERIFY WITH CA. Listed IndiaMART price: ₹9,00,000.",
	"FG-SP-01": "HSN 8438 / 843880 (food-processing machinery; not sugarcane 8459) — VERIFY WITH CA. Listed IndiaMART price: ₹7,00,000 (excl. tax).",
	"FG-HP-01": "HSN 8438 / 843880 (food-processing machinery) — VERIFY WITH CA. Listed IndiaMART price: ₹3,00,000.",
	"FG-CV-01": "HSN 8428 / 842890 (conveyors) — VERIFY WITH CA. PLACEHOLDER PRICE ₹25,000/m — confirm with client.",
	"FG-DR-01": "HSN 8419 / 841989 (dryers) — VERIFY WITH CA. PLACEHOLDER PRICE ₹10,00,000 — confirm with client.",
	"FG-PP-01": "HSN 8438 / 843880 (food-processing machinery) — VERIFY WITH CA. PLACEHOLDER PRICE ₹6,00,000 — confirm with client.",
	"FG-BM-01": "HSN 8438 / 843880 (food-processing machinery) — VERIFY WITH CA. PLACEHOLDER PRICE ₹8,00,000 — confirm with client.",
	"SFG-SP-LASER": "HSN 721923 (SS304 laser-cut sheet kit) — verify with CA.",
	"RM-SS304-SH-2MM": "HSN 721923 — verify with CA. PLACEHOLDER RATE ₹245/kg (1 Sheet = 25 Kg approx).",
	"RM-SS304-SH-3MM": "HSN 721923 — verify with CA. PLACEHOLDER RATE ₹250/kg (1 Sheet = 38 Kg approx).",
	"RM-SS304-PIPE-50": "HSN 730411 — verify with CA. PLACEHOLDER RATE ₹260/kg.",
	"RM-SS304-ANG-50": "HSN 721699 — verify with CA. PLACEHOLDER RATE ₹240/kg.",
	"RM-MS-CH-100": "HSN 721699 — verify with CA. PLACEHOLDER RATE ₹65/kg.",
	"BO-MOT-5HP": "HSN 850132 — verify with supplier invoice / CA.",
	"BO-GB-01": "HSN 848310 — verify with supplier invoice / CA.",
	"BO-BRG-6206": "HSN 848210 — verify with supplier invoice / CA.",
	"BO-PUMP-2HP": "HSN 841319 — verify with supplier invoice / CA.",
	"BO-BELT-01": "HSN 401019 — verify with supplier invoice / CA.",
	"CONS-WELD-SS": "HSN 831130 — verify with CA.",
	"CONS-ARGON": "HSN 831130 (or 280421 for Argon gas) — verify with CA.",
	"CONS-DISC": "HSN 831130 (or 6804 for abrasive discs) — verify with CA.",
	"CONS-POLISH": "HSN 831130 (or 3405 for polishing paste) — verify with CA.",
	"SCRAP-SS304": "HSN 720421 (SS scrap) — verify with CA.",
	"SV-INSTALL": "SAC 998711 — verify with CA. PLACEHOLDER PRICE ₹50,000/machine.",
	"SV-AMC": "SAC 998711 — verify with CA. PLACEHOLDER PRICE ₹45,000/year.",
	"SV-VISIT": "SAC 998711 — verify with CA. PLACEHOLDER PRICE ₹4,500/visit.",
	"SV-LASER": "SAC 998873 (metal job work) — verify with CA. PLACEHOLDER RATE ₹4,500/set.",
}

SHEET_UOM_CONVERSIONS = {
	"RM-SS304-SH-2MM": 25.0,
	"RM-SS304-SH-3MM": 38.0,
}

UTM_SOURCES = ("IndiaMART", "Referral", "Phone", "Exhibition")

HIDDEN_WORKSPACES = (
	"Website",
	"Flow",
	"Quality",
	"Assets",
	"Integrations",
	"Build",
	"Income Tax India",
)

QUOTATION_PRINT_FORMAT = "SM Industries Quotation"

QUOTATION_PRINT_HTML = """
<style>
  .sm-quote { font-family: Arial, Helvetica, sans-serif; color: #222; font-size: 11px; line-height: 1.45; }
  .sm-title-bar { background: #1f4e79; color: #fff; padding: 6px 12px; font-size: 14px; font-weight: 700; display: flex; justify-content: space-between; margin: 8px 0 12px 0; border-radius: 3px; }
  .sm-grid { width: 100%; border-collapse: collapse; margin-bottom: 12px; }
  .sm-grid td { vertical-align: top; padding: 4px 6px; }
  .sm-box { border: 1px solid #d0d7de; border-radius: 4px; padding: 8px 10px; background: #fafbfc; }
  .sm-table { width: 100%; border-collapse: collapse; margin-top: 8px; }
  .sm-table th { background: #eef3f8; color: #1f4e79; border: 1px solid #c5d0dc; padding: 6px; text-align: left; font-size: 10.5px; }
  .sm-table td { border: 1px solid #d0d7de; padding: 6px; vertical-align: top; }
  .sm-num { text-align: right; white-space: nowrap; }
  .sm-totals { width: 42%; margin-left: auto; margin-top: 10px; border-collapse: collapse; }
  .sm-totals td { padding: 4px 8px; border-bottom: 1px solid #e5e7eb; }
  .sm-totals tr.grand td { font-weight: 700; font-size: 12.5px; background: #eef3f8; color: #1f4e79; border-top: 2px solid #1f4e79; }
  .sm-terms { margin-top: 14px; border: 1px solid #d0d7de; border-radius: 4px; padding: 10px 12px; background: #fff; }
  .sm-terms h4 { margin: 0 0 6px 0; color: #1f4e79; font-size: 11.5px; border-bottom: 1px solid #e5e7eb; padding-bottom: 4px; }
  .sm-terms ul { margin: 4px 0 0 16px; padding: 0; }
  .sm-terms li { margin-bottom: 3px; }
</style>
<div class="sm-quote">
  {% if letter_head %}<div>{{ letter_head }}</div>{% endif %}
  <div class="sm-title-bar">
    <span>QUOTATION / TECHNO-COMMERCIAL OFFER</span>
    <span>{{ doc.name }}</span>
  </div>

  <table class="sm-grid">
    <tr>
      <td style="width: 56%; padding-left: 0;">
        <div class="sm-box">
          <div style="font-weight:700; color:#1f4e79; margin-bottom:3px;">TO (CUSTOMER):</div>
          <div style="font-size:12px; font-weight:700;">{{ doc.customer_name or doc.party_name }}</div>
          {% if doc.address_display %}<div>{{ doc.address_display }}</div>{% endif %}
          {% if doc.contact_display %}<div><b>Attn:</b> {{ doc.contact_display }}</div>{% endif %}
        </div>
      </td>
      <td style="width: 44%; padding-right: 0;">
        <div class="sm-box">
          <div><b>Quotation No:</b> {{ doc.name }}</div>
          <div><b>Date:</b> {{ doc.get_formatted("transaction_date") }}</div>
          <div><b>Valid Till:</b> {{ doc.get_formatted("valid_till") }}</div>
          <div><b>Payment Terms:</b> {{ doc.payment_terms_template or "40% Advance / 50% Before Dispatch / 10% After Installation" }}</div>
          <div><b>Material Spec:</b> Food-Grade SS304</div>
        </div>
      </td>
    </tr>
  </table>

  <table class="sm-table">
    <thead>
      <tr>
        <th style="width:5%;">#</th>
        <th style="width:45%;">Machine / Scope Description</th>
        <th style="width:10%;">HSN/SAC</th>
        <th style="width:8%;" class="sm-num">Qty</th>
        <th style="width:15%;" class="sm-num">Unit Rate</th>
        <th style="width:17%;" class="sm-num">Amount (INR)</th>
      </tr>
    </thead>
    <tbody>
      {% for row in doc.items %}
      <tr>
        <td>{{ row.idx }}</td>
        <td>
          <b>{{ row.item_name }}</b> <span style="color:#666;">({{ row.item_code }})</span><br>
          <span style="color:#444; font-size:10px;">{{ row.description }}</span>
        </td>
        <td>{{ row.gst_hsn_code or "-" }}</td>
        <td class="sm-num">{{ row.get_formatted("qty") }} {{ row.uom }}</td>
        <td class="sm-num">{{ row.get_formatted("rate") }}</td>
        <td class="sm-num">{{ row.get_formatted("amount") }}</td>
      </tr>
      {% endfor %}
    </tbody>
  </table>

  <table class="sm-totals">
    <tr><td><b>Sub Total</b></td><td class="sm-num">{{ doc.get_formatted("net_total") }}</td></tr>
    {% for tax in doc.taxes %}
    <tr><td>{{ tax.description }}</td><td class="sm-num">{{ tax.get_formatted("tax_amount") }}</td></tr>
    {% endfor %}
    <tr class="grand"><td>Grand Total</td><td class="sm-num">{{ doc.get_formatted("grand_total") }}</td></tr>
    <tr><td colspan="2" style="font-size:10px; color:#555;"><b>In Words:</b> {{ doc.in_words }}</td></tr>
  </table>

  <div class="sm-terms">
    <h4>Technical Specifications &amp; Commercial Terms</h4>
    <ul>
      <li><b>Construction Material:</b> Contact parts in Food-Grade SS304 stainless steel; heavy-duty bearings, electric motors &amp; reduction gearboxes.</li>
      <li><b>Capacity &amp; Customisation:</b> Built to order as per site visit measurements for your tapioca/sago mill line.</li>
      <li><b>Delivery Lead Time:</b> 4 to 6 weeks from receipt of 40% advance payment and drawing confirmation.</li>
      <li><b>Warranty:</b> 12 months from commissioning against manufacturing defects (excludes normal wear parts/electrical surges).</li>
      <li><b>Payment Schedule:</b> 40% Advance with Order | 50% Prior to Dispatch (after shop-floor trial run) | 10% after Installation &amp; Trial Run.</li>
      <li><b>Freight &amp; Unloading:</b> Ex-Works Rasipuram; transport &amp; e-Way Bill arranged on actuals.</li>
    </ul>
  </div>

  <div style="margin-top: 24px; display: flex; justify-content: space-between;">
    <div style="width:45%;"><b>Customer Acceptance</b><br><br><br>Signature &amp; Seal</div>
    <div style="width:45%; text-align:right;"><b>For S M Industries, Rasipuram</b><br><br><br>S Sekar (Proprietor)</div>
  </div>
</div>
"""


def has_app_permission():
	"""Allow any logged-in Desk User to see S M Industries on the apps screen."""
	if frappe.session.user == "Guest":
		return False
	return "Desk User" in frappe.get_roles()


def _mark_setup_complete():
	if frappe.db.exists("Installed Application", {"app_name": "cust_sm_erp"}):
		frappe.db.set_value("Installed Application", {"app_name": "cust_sm_erp"}, "is_setup_complete", 1)


def after_install():
	"""Run idempotent setup after app installation."""
	_mark_setup_complete()
	ensure_setup()


def after_migrate():
	"""Run idempotent setup after bench migrate."""
	_mark_setup_complete()
	ensure_setup()


def ensure_setup():
	"""Configure S M Industries company, masters, BOMs, custom fields, and workspace."""
	setup_company_and_fiscal_year()
	setup_letter_head_and_address()
	setup_warehouses()
	setup_company_defaults()
	setup_settings()
	setup_tax_templates()
	setup_custom_fields()
	setup_items_and_prices()
	setup_workstations_and_operations()
	setup_boms()
	setup_reports()
	setup_sales_person_and_crm_terms()
	setup_indiamart_settings()
	setup_quotation_print_format()
	setup_dashboard_and_workspace()
	setup_sidebar_and_dock()
	hide_unused_workspaces()
	frappe.clear_cache()


def setup_company_and_fiscal_year():
	"""Ensure Company S M Industries and Fiscal Year 2026-2027 exist."""
	if not frappe.db.exists("Company", COMPANY):
		if not frappe.is_setup_complete():
			from frappe.desk.page.setup_wizard.setup_wizard import setup_complete

			setup_complete(
				{
					"language": "English",
					"country": "India",
					"timezone": "Asia/Kolkata",
					"currency": "INR",
					"full_name": "S Sekar",
					"email": "sekar@smindustries-demo.in",
					"password": "admin",
					"company_name": COMPANY,
					"company_abbr": COMPANY_ABBR,
					"company_tagline": "Manufacturers of Sago & Starch Processing Machinery",
					"bank_account": "HDFC Bank - Rasipuram",
					"chart_of_accounts": "India - Chart of Accounts",
					"fy_start_date": "2026-04-01",
					"fy_end_date": "2027-03-31",
					"domain": "Manufacturing",
					"company_gstin": COMPANY_GSTIN,
					"gst_category": "Registered Regular",
					"enable_audit_trail": 0,
					"persona_implementing_for": "My Company",
					"persona_company_size": "11-50",
					"persona_industry": "Manufacturing",
					"module_accounting": 1,
					"module_stock": 1,
					"module_manufacturing": 1,
					"module_projects": 1,
				}
			)
			for app in frappe.get_installed_apps():
				if frappe.db.exists("Installed Application", {"app_name": app}):
					frappe.db.set_value("Installed Application", {"app_name": app}, "is_setup_complete", 1)

		if not frappe.db.exists("Company", COMPANY):
			frappe.get_doc(
				{
					"doctype": "Company",
					"company_name": COMPANY,
					"abbr": COMPANY_ABBR,
					"default_currency": "INR",
					"country": "India",
					"chart_of_accounts": "India - Chart of Accounts",
					"domain": "Manufacturing",
					"gstin": COMPANY_GSTIN,
					"gst_category": "Registered Regular",
				}
			).insert(ignore_permissions=True)

	fy_name = frappe.db.get_value(
		"Fiscal Year",
		{"year_start_date": "2026-04-01", "year_end_date": "2027-03-31"},
		"name",
	)
	if not fy_name and frappe.db.exists("Fiscal Year", FISCAL_YEAR):
		fy_name = FISCAL_YEAR

	if not fy_name:
		frappe.get_doc(
			{
				"doctype": "Fiscal Year",
				"year": FISCAL_YEAR,
				"year_start_date": "2026-04-01",
				"year_end_date": "2027-03-31",
				"companies": [{"company": COMPANY}],
			}
		).insert(ignore_permissions=True)
	else:
		fy_doc = frappe.get_doc("Fiscal Year", fy_name)
		if not any(row.company == COMPANY for row in fy_doc.companies):
			fy_doc.append("companies", {"company": COMPANY})
			fy_doc.save(ignore_permissions=True)


def setup_letter_head_and_address():
	"""Ensure Letter Head and Rasipuram Billing/Shipping Address exist for S M Industries."""
	if not frappe.db.exists("Letter Head", LETTER_HEAD_NAME):
		frappe.get_doc(
			{
				"doctype": "Letter Head",
				"letter_head_name": LETTER_HEAD_NAME,
				"is_default": 1,
				"source": "HTML",
				"content": f"""
<div style="border-bottom: 2px solid #1f4e79; padding-bottom: 8px; margin-bottom: 10px; display: flex; justify-content: space-between; align-items: flex-end; font-family: Arial, sans-serif;">
  <div>
    <div style="font-size: 20px; font-weight: 700; color: #1f4e79; letter-spacing: 0.5px;">S M INDUSTRIES</div>
    <div style="font-size: 11px; color: #444; font-weight: 600;">Manufacturers of Sago &amp; Starch Processing Machinery</div>
    <div style="font-size: 10px; color: #666; margin-top: 2px;">Salem Main Road, Rasipuram, Namakkal District, Tamil Nadu - 637408</div>
  </div>
  <div style="text-align: right; font-size: 10px; color: #444;">
    <div><b>GSTIN:</b> {COMPANY_GSTIN}</div>
    <div><b>Ph:</b> +91 98427 55100 | <b>Email:</b> sales@smindustries-demo.in</div>
  </div>
</div>
""",
				"footer": '<div style="text-align:center; font-size:9px; color:#666; border-top:1px solid #ddd; padding-top:4px;">S M Industries, Rasipuram | SS304 Sago &amp; Tapioca Starch Machinery | Subject to Namakkal Jurisdiction</div>',
			}
		).insert(ignore_permissions=True)

	addr_title = "S M Industries - Rasipuram"
	if not frappe.db.exists("Address", {"address_title": addr_title}):
		frappe.get_doc(
			{
				"doctype": "Address",
				"address_title": addr_title,
				"address_type": "Billing",
				"address_line1": "Plot 14, Salem Main Road",
				"address_line2": "Rasipuram",
				"city": "Rasipuram",
				"county": "Namakkal",
				"state": "Tamil Nadu",
				"country": "India",
				"pincode": "637408",
				"gstin": COMPANY_GSTIN,
				"gst_category": "Registered Regular",
				"is_primary_address": 1,
				"is_shipping_address": 1,
				"is_your_company_address": 1,
				"phone": "+91 98427 55100",
				"email_id": "sales@smindustries-demo.in",
				"links": [{"link_doctype": "Company", "link_name": COMPANY}],
			}
		).insert(ignore_permissions=True)


def setup_warehouses():
	"""Ensure all 8 SMI warehouses exist under All Warehouses - SMI."""
	parent_wh = f"All Warehouses - {COMPANY_ABBR}"
	if not frappe.db.exists("Warehouse", parent_wh):
		parent_wh = frappe.db.get_value("Warehouse", {"company": COMPANY, "is_group": 1}, "name")

	for wh_name in WAREHOUSES:
		full_name = f"{wh_name} - {COMPANY_ABBR}"
		if not frappe.db.exists("Warehouse", full_name):
			frappe.get_doc(
				{
					"doctype": "Warehouse",
					"warehouse_name": wh_name,
					"parent_warehouse": parent_wh,
					"company": COMPANY,
					"is_group": 0,
				}
			).insert(ignore_permissions=True)


def setup_company_defaults():
	"""Set GSTIN, contact info, letter head, warehouses, and operating cost account on Company."""
	comp_doc = frappe.get_doc("Company", COMPANY)
	desired = {
		"gstin": COMPANY_GSTIN,
		"gst_category": "Registered Regular",
		"phone_no": "+91 98427 55100",
		"email": "sales@smindustries-demo.in",
		"website": "https://www.indiamart.com/sm-industries-rasipuram/",
		"default_letter_head": LETTER_HEAD_NAME,
		"default_wip_warehouse": f"Work In Progress - {COMPANY_ABBR}",
		"default_fg_warehouse": f"Finished Goods - {COMPANY_ABBR}",
		"default_scrap_warehouse": f"Scrap - {COMPANY_ABBR}",
	}
	if comp_doc.meta.has_field("default_gst_rate"):
		desired["default_gst_rate"] = "18.0"

	op_acct = f"Expenses Included In Valuation - {COMPANY_ABBR}"
	if frappe.db.exists("Account", op_acct):
		desired["default_operating_cost_account"] = op_acct

	dirty = False
	for field, value in desired.items():
		if comp_doc.get(field) != value:
			comp_doc.set(field, value)
			dirty = True

	if dirty:
		comp_doc.save(ignore_permissions=True)


def setup_settings():
	"""Configure Stock Settings, GST Settings, and Manufacturing Settings idempotently."""
	if cint(frappe.db.get_single_value("Stock Settings", "enable_serial_and_batch_no_for_item")) != 1:
		frappe.db.set_single_value("Stock Settings", "enable_serial_and_batch_no_for_item", 1)

	if frappe.db.exists("DocType", "GST Settings"):
		gst_settings = frappe.get_doc("GST Settings")
		if hasattr(gst_settings, "min_hsn_digits") and cint(gst_settings.min_hsn_digits) != 4:
			gst_settings.min_hsn_digits = 4
			gst_settings.save(ignore_permissions=True)

	ms = frappe.get_doc("Manufacturing Settings")
	ms_desired = {
		"disable_capacity_planning": 1,
		"backflush_raw_materials_based_on": "Material Transferred for Manufacture",
		"default_wip_warehouse": f"Work In Progress - {COMPANY_ABBR}",
		"default_fg_warehouse": f"Finished Goods - {COMPANY_ABBR}",
		"default_scrap_warehouse": f"Scrap - {COMPANY_ABBR}",
	}
	dirty = False
	for field, value in ms_desired.items():
		if ms.get(field) != value:
			ms.set(field, value)
			dirty = True
	if dirty:
		ms.save(ignore_permissions=True)


def setup_tax_templates():
	"""Mark in-state GST Sales and Purchase tax templates as default for SMI."""
	sales_tpl = f"Output GST In-state - {COMPANY_ABBR}"
	if frappe.db.exists("Sales Taxes and Charges Template", sales_tpl):
		if not cint(frappe.db.get_value("Sales Taxes and Charges Template", sales_tpl, "is_default")):
			frappe.db.set_value("Sales Taxes and Charges Template", sales_tpl, "is_default", 1)

	purchase_tpl = f"Input GST In-state - {COMPANY_ABBR}"
	if frappe.db.exists("Purchase Taxes and Charges Template", purchase_tpl):
		if not cint(frappe.db.get_value("Purchase Taxes and Charges Template", purchase_tpl, "is_default")):
			frappe.db.set_value("Purchase Taxes and Charges Template", purchase_tpl, "is_default", 1)


def setup_custom_fields():
	"""Create Item-custom_hsn_and_price_notes custom field if missing."""
	cf_name = "Item-custom_hsn_and_price_notes"
	if not frappe.db.exists("Custom Field", cf_name):
		frappe.get_doc(
			{
				"doctype": "Custom Field",
				"dt": "Item",
				"fieldname": "custom_hsn_and_price_notes",
				"label": "HSN & Pricing Notes",
				"fieldtype": "Small Text",
				"insert_after": "gst_hsn_code",
				"in_list_view": 0,
				"read_only": 0,
			}
		).insert(ignore_permissions=True)


def _pick_hsn(*candidates):
	for code in candidates:
		if frappe.db.exists("GST HSN Code", code):
			return code
	return candidates[0]


def _get_item_catalog():
	hsn_food_mach = _pick_hsn("843880", "8438")
	hsn_conveyor = _pick_hsn("842890", "8428")
	hsn_dryer = _pick_hsn("841989", "841919", "8419")
	hsn_ss_sheet = _pick_hsn("721923", "7219")
	hsn_ss_pipe = _pick_hsn("730411", "7304")
	hsn_ss_ang = _pick_hsn("721699", "7216")
	hsn_motor = _pick_hsn("850132", "8501")
	hsn_gearbox = _pick_hsn("848310", "8483")
	hsn_bearing = _pick_hsn("848210", "848310", "8483")
	hsn_pump = _pick_hsn("841319", "8413")
	hsn_belt = _pick_hsn("401019", "4010")
	hsn_weld = _pick_hsn("831130", "8311")
	hsn_svc_install = _pick_hsn("998711", "9987")
	hsn_svc_job = _pick_hsn("998873", "998860", "9988")
	hsn_scrap = _pick_hsn("720421", "7204")

	return [
		{
			"item_code": "FG-RW-01",
			"item_name": "Root Washer with Water Tank",
			"item_group": "Sago Machinery",
			"stock_uom": "Nos",
			"is_stock_item": 1,
			"has_serial_no": 1,
			"serial_no_series": "SMI-RW-.YYYY.-.####",
			"gst_hsn_code": hsn_food_mach,
			"valuation_rate": 620000,
			"standard_rate": 900000,
			"default_warehouse": f"Finished Goods - {COMPANY_ABBR}",
			"is_sales_item": 1,
			"is_purchase_item": 0,
			"description": "SS304 Tapioca Root Washer with integrated water storage tank & 2 HP recirculation pump. Listed price. [HSN 843880 - verify with CA]",
			"warranty_period": 365,
		},
		{
			"item_code": "FG-SP-01",
			"item_name": "Tapioca Skin Peeler Machine",
			"item_group": "Sago Machinery",
			"stock_uom": "Nos",
			"is_stock_item": 1,
			"has_serial_no": 1,
			"serial_no_series": "SMI-SP-.YYYY.-.####",
			"gst_hsn_code": hsn_food_mach,
			"valuation_rate": 460000,
			"standard_rate": 700000,
			"default_warehouse": f"Finished Goods - {COMPANY_ABBR}",
			"is_sales_item": 1,
			"is_purchase_item": 0,
			"description": "SS304 Tapioca/Cassava Skin Peeler Machine with 5 HP motor, reduction gearbox & quick-service drum access. Listed price (excl. tax). [HSN 843880 - verify with CA]",
			"warranty_period": 365,
		},
		{
			"item_code": "FG-HP-01",
			"item_name": "Root Storage Hopper",
			"item_group": "Sago Machinery",
			"stock_uom": "Nos",
			"is_stock_item": 1,
			"has_serial_no": 1,
			"serial_no_series": "SMI-HP-.YYYY.-.####",
			"gst_hsn_code": hsn_food_mach,
			"valuation_rate": 195000,
			"standard_rate": 300000,
			"default_warehouse": f"Finished Goods - {COMPANY_ABBR}",
			"is_sales_item": 1,
			"is_purchase_item": 0,
			"description": "Xylo Root Storage Hopper for tapioca roots feeding into washer. Listed price. [HSN 843880 - verify with CA]",
			"warranty_period": 365,
		},
		{
			"item_code": "FG-CV-01",
			"item_name": "Belt Conveyor, Food Grade (per metre)",
			"item_group": "Sago Machinery",
			"stock_uom": "Meter",
			"is_stock_item": 1,
			"has_serial_no": 1,
			"serial_no_series": "SMI-CV-.YYYY.-.####",
			"gst_hsn_code": hsn_conveyor,
			"valuation_rate": 16500,
			"standard_rate": 25000,
			"default_warehouse": f"Finished Goods - {COMPANY_ABBR}",
			"is_sales_item": 1,
			"is_purchase_item": 0,
			"description": "SS304 food-grade belt conveyor linking processing stages (priced per metre). [PLACEHOLDER PRICE - verify with client] [HSN 842890 - verify with CA]",
			"warranty_period": 365,
		},
		{
			"item_code": "FG-DR-01",
			"item_name": "Hot Air Dryer",
			"item_group": "Sago Machinery",
			"stock_uom": "Nos",
			"is_stock_item": 1,
			"has_serial_no": 1,
			"serial_no_series": "SMI-DR-.YYYY.-.####",
			"gst_hsn_code": hsn_dryer,
			"valuation_rate": 680000,
			"standard_rate": 1000000,
			"default_warehouse": f"Finished Goods - {COMPANY_ABBR}",
			"is_sales_item": 1,
			"is_purchase_item": 0,
			"description": "SS304 Hot Air & Cooling Dryer for sago pearls. [PLACEHOLDER PRICE - verify with client] [HSN 841989 - verify with CA]",
			"warranty_period": 365,
		},
		{
			"item_code": "FG-PP-01",
			"item_name": "Pulp Pressing Machine",
			"item_group": "Sago Machinery",
			"stock_uom": "Nos",
			"is_stock_item": 1,
			"has_serial_no": 1,
			"serial_no_series": "SMI-PP-.YYYY.-.####",
			"gst_hsn_code": hsn_food_mach,
			"valuation_rate": 410000,
			"standard_rate": 600000,
			"default_warehouse": f"Finished Goods - {COMPANY_ABBR}",
			"is_sales_item": 1,
			"is_purchase_item": 0,
			"description": "SS304 Pulp Pressing Machine for dewatering settled tapioca starch. [PLACEHOLDER PRICE - verify with client] [HSN 843880 - verify with CA]",
			"warranty_period": 365,
		},
		{
			"item_code": "FG-BM-01",
			"item_name": "Ball Making (Globulation) Machine",
			"item_group": "Sago Machinery",
			"stock_uom": "Nos",
			"is_stock_item": 1,
			"has_serial_no": 1,
			"serial_no_series": "SMI-BM-.YYYY.-.####",
			"gst_hsn_code": hsn_food_mach,
			"valuation_rate": 540000,
			"standard_rate": 800000,
			"default_warehouse": f"Finished Goods - {COMPANY_ABBR}",
			"is_sales_item": 1,
			"is_purchase_item": 0,
			"description": "SS304 Sago Ball Making (Globulation) Machine. [PLACEHOLDER PRICE - verify with client] [HSN 843880 - verify with CA]",
			"warranty_period": 365,
		},
		{
			"item_code": "SFG-SP-LASER",
			"item_name": "Laser Cut SS304 Drum & Side Plate Kit (Skin Peeler)",
			"item_group": "Sub Assemblies",
			"stock_uom": "Set",
			"is_stock_item": 1,
			"is_sub_contracted_item": 1,
			"gst_hsn_code": hsn_ss_sheet,
			"valuation_rate": 29500,
			"standard_rate": 0,
			"default_warehouse": f"Work In Progress - {COMPANY_ABBR}",
			"is_sales_item": 0,
			"is_purchase_item": 1,
			"description": "Laser-cut SS304 3mm plate kit (100 kg SS304 sheet processed at Kovai Laser Cutting Works).",
		},
		{
			"item_code": "RM-SS304-SH-2MM",
			"item_name": "SS304 Sheet 2 mm",
			"item_group": "SS Raw Material",
			"stock_uom": "Kg",
			"purchase_uom": "Sheet",
			"is_stock_item": 1,
			"gst_hsn_code": hsn_ss_sheet,
			"valuation_rate": 245,
			"standard_rate": 245,
			"default_warehouse": f"Raw Material Store - {COMPANY_ABBR}",
			"is_sales_item": 0,
			"is_purchase_item": 1,
			"description": "Food-grade SS304 sheet 2 mm thickness. [PLACEHOLDER RATE]",
		},
		{
			"item_code": "RM-SS304-SH-3MM",
			"item_name": "SS304 Sheet 3 mm",
			"item_group": "SS Raw Material",
			"stock_uom": "Kg",
			"purchase_uom": "Sheet",
			"is_stock_item": 1,
			"gst_hsn_code": hsn_ss_sheet,
			"valuation_rate": 250,
			"standard_rate": 250,
			"default_warehouse": f"Raw Material Store - {COMPANY_ABBR}",
			"is_sales_item": 0,
			"is_purchase_item": 1,
			"description": "Food-grade SS304 sheet 3 mm thickness. [PLACEHOLDER RATE]",
		},
		{
			"item_code": "RM-SS304-PIPE-50",
			"item_name": "SS304 Pipe 50 mm",
			"item_group": "SS Raw Material",
			"stock_uom": "Kg",
			"purchase_uom": "Kg",
			"is_stock_item": 1,
			"gst_hsn_code": hsn_ss_pipe,
			"valuation_rate": 260,
			"standard_rate": 260,
			"default_warehouse": f"Raw Material Store - {COMPANY_ABBR}",
			"is_sales_item": 0,
			"is_purchase_item": 1,
			"description": "SS304 seamless pipe 50 mm OD. [PLACEHOLDER RATE]",
		},
		{
			"item_code": "RM-SS304-ANG-50",
			"item_name": "SS304 Angle 50x50x5",
			"item_group": "SS Raw Material",
			"stock_uom": "Kg",
			"purchase_uom": "Kg",
			"is_stock_item": 1,
			"gst_hsn_code": hsn_ss_ang,
			"valuation_rate": 240,
			"standard_rate": 240,
			"default_warehouse": f"Raw Material Store - {COMPANY_ABBR}",
			"is_sales_item": 0,
			"is_purchase_item": 1,
			"description": "SS304 structural angle 50x50x5 mm. [PLACEHOLDER RATE]",
		},
		{
			"item_code": "RM-MS-CH-100",
			"item_name": "MS Channel 100 mm",
			"item_group": "SS Raw Material",
			"stock_uom": "Kg",
			"purchase_uom": "Kg",
			"is_stock_item": 1,
			"gst_hsn_code": hsn_ss_ang,
			"valuation_rate": 65,
			"standard_rate": 65,
			"default_warehouse": f"Raw Material Store - {COMPANY_ABBR}",
			"is_sales_item": 0,
			"is_purchase_item": 1,
			"description": "Mild steel channel 100 mm for non-food-grade base frames. [PLACEHOLDER RATE]",
		},
		{
			"item_code": "BO-MOT-5HP",
			"item_name": "Electric Motor 5 HP",
			"item_group": "Bought-Out",
			"stock_uom": "Nos",
			"is_stock_item": 1,
			"gst_hsn_code": hsn_motor,
			"valuation_rate": 18500,
			"standard_rate": 18500,
			"default_warehouse": f"Bought-Out Parts Store - {COMPANY_ABBR}",
			"is_sales_item": 0,
			"is_purchase_item": 1,
			"description": "3-Phase TEFC Electric Motor 5 HP 1440 RPM.",
		},
		{
			"item_code": "BO-GB-01",
			"item_name": "Gearbox (Reduction)",
			"item_group": "Bought-Out",
			"stock_uom": "Nos",
			"is_stock_item": 1,
			"gst_hsn_code": hsn_gearbox,
			"valuation_rate": 14000,
			"standard_rate": 14000,
			"default_warehouse": f"Bought-Out Parts Store - {COMPANY_ABBR}",
			"is_sales_item": 0,
			"is_purchase_item": 1,
			"description": "Heavy-duty helical reduction gearbox for peeler/washer drive.",
		},
		{
			"item_code": "BO-BRG-6206",
			"item_name": "Bearing 6206",
			"item_group": "Bought-Out",
			"stock_uom": "Nos",
			"is_stock_item": 1,
			"gst_hsn_code": hsn_bearing,
			"valuation_rate": 450,
			"standard_rate": 650,
			"default_warehouse": f"Bought-Out Parts Store - {COMPANY_ABBR}",
			"is_sales_item": 1,
			"is_purchase_item": 1,
			"description": "Deep groove ball bearing 6206-2RS (also stocked in Spares for service).",
		},
		{
			"item_code": "BO-PUMP-2HP",
			"item_name": "Water Pump 2 HP",
			"item_group": "Bought-Out",
			"stock_uom": "Nos",
			"is_stock_item": 1,
			"gst_hsn_code": hsn_pump,
			"valuation_rate": 12500,
			"standard_rate": 12500,
			"default_warehouse": f"Bought-Out Parts Store - {COMPANY_ABBR}",
			"is_sales_item": 0,
			"is_purchase_item": 1,
			"description": "2 HP centrifugal water recirculation pump for Root Washer.",
		},
		{
			"item_code": "BO-BELT-01",
			"item_name": "Conveyor Belt, Food Grade (per metre)",
			"item_group": "Bought-Out",
			"stock_uom": "Meter",
			"is_stock_item": 1,
			"gst_hsn_code": hsn_belt,
			"valuation_rate": 3200,
			"standard_rate": 3200,
			"default_warehouse": f"Bought-Out Parts Store - {COMPANY_ABBR}",
			"is_sales_item": 0,
			"is_purchase_item": 1,
			"description": "Food-grade PU/PVC conveyor belt per metre.",
		},
		{
			"item_code": "CONS-WELD-SS",
			"item_name": "Welding Rod (SS304)",
			"item_group": "Consumables",
			"stock_uom": "Kg",
			"is_stock_item": 1,
			"gst_hsn_code": hsn_weld,
			"valuation_rate": 420,
			"standard_rate": 420,
			"default_warehouse": f"Consumables - {COMPANY_ABBR}",
			"is_sales_item": 0,
			"is_purchase_item": 1,
			"description": "SS304 TIG/Arc welding electrodes.",
		},
		{
			"item_code": "CONS-ARGON",
			"item_name": "Argon Gas Cylinder",
			"item_group": "Consumables",
			"stock_uom": "Nos",
			"is_stock_item": 1,
			"gst_hsn_code": hsn_weld,
			"valuation_rate": 1800,
			"standard_rate": 1800,
			"default_warehouse": f"Consumables - {COMPANY_ABBR}",
			"is_sales_item": 0,
			"is_purchase_item": 1,
			"description": "Industrial Argon gas refill cylinder for SS TIG welding.",
		},
		{
			"item_code": "CONS-DISC",
			"item_name": "Grinding Disc 4 inch",
			"item_group": "Consumables",
			"stock_uom": "Nos",
			"is_stock_item": 1,
			"gst_hsn_code": hsn_weld,
			"valuation_rate": 65,
			"standard_rate": 65,
			"default_warehouse": f"Consumables - {COMPANY_ABBR}",
			"is_sales_item": 0,
			"is_purchase_item": 1,
			"description": "SS grinding & flap disc 4 inch.",
		},
		{
			"item_code": "CONS-POLISH",
			"item_name": "SS Polishing Compound",
			"item_group": "Consumables",
			"stock_uom": "Kg",
			"is_stock_item": 1,
			"gst_hsn_code": hsn_weld,
			"valuation_rate": 350,
			"standard_rate": 350,
			"default_warehouse": f"Consumables - {COMPANY_ABBR}",
			"is_sales_item": 0,
			"is_purchase_item": 1,
			"description": "Buffing and mirror polishing compound for food-grade SS304.",
		},
		{
			"item_code": "SCRAP-SS304",
			"item_name": "SS304 Offcut Scrap",
			"item_group": "Scrap",
			"stock_uom": "Kg",
			"is_stock_item": 1,
			"gst_hsn_code": hsn_scrap,
			"valuation_rate": 110,
			"standard_rate": 110,
			"default_warehouse": f"Scrap - {COMPANY_ABBR}",
			"is_sales_item": 1,
			"is_purchase_item": 0,
			"description": "SS304 sheet and pipe offcut scrap (resale value tracked).",
		},
		{
			"item_code": "SV-INSTALL",
			"item_name": "Installation & Commissioning",
			"item_group": "Services",
			"stock_uom": "Nos",
			"is_stock_item": 0,
			"gst_hsn_code": hsn_svc_install,
			"valuation_rate": 0,
			"standard_rate": 50000,
			"is_sales_item": 1,
			"is_purchase_item": 0,
			"description": "On-site machinery installation, alignment & trial run commissioning at customer mill (per machine). [PLACEHOLDER PRICE]",
		},
		{
			"item_code": "SV-AMC",
			"item_name": "Annual Maintenance Contract",
			"item_group": "Services",
			"stock_uom": "Nos",
			"is_stock_item": 0,
			"gst_hsn_code": hsn_svc_install,
			"valuation_rate": 0,
			"standard_rate": 45000,
			"is_sales_item": 1,
			"is_purchase_item": 0,
			"description": "Annual preventive maintenance & seasonal breakdown priority service. [PLACEHOLDER PRICE]",
		},
		{
			"item_code": "SV-VISIT",
			"item_name": "Service Visit Charge",
			"item_group": "Services",
			"stock_uom": "Nos",
			"is_stock_item": 0,
			"gst_hsn_code": hsn_svc_install,
			"valuation_rate": 0,
			"standard_rate": 4500,
			"is_sales_item": 1,
			"is_purchase_item": 0,
			"description": "Technician breakdown service visit charge (out-of-warranty). [PLACEHOLDER PRICE]",
		},
		{
			"item_code": "SV-LASER",
			"item_name": "Laser Cutting (Job Work)",
			"item_group": "Services",
			"stock_uom": "Set",
			"is_stock_item": 0,
			"gst_hsn_code": hsn_svc_job,
			"valuation_rate": 0,
			"standard_rate": 4500,
			"is_sales_item": 0,
			"is_purchase_item": 1,
			"description": "Subcontracted CNC laser cutting job work on SS304 sheets. [PLACEHOLDER RATE]",
		},
	]


def _ensure_item_price(item_code, price_list, rate):
	if not frappe.db.exists("Item Price", {"item_code": item_code, "price_list": price_list}):
		frappe.get_doc(
			{
				"doctype": "Item Price",
				"item_code": item_code,
				"price_list": price_list,
				"price_list_rate": rate,
				"currency": "INR",
			}
		).insert(ignore_permissions=True)


def setup_items_and_prices():
	"""Ensure UOMs, Item Groups, all 27 Items with HSN notes & Sheet/Kg UOMs, and Item Prices exist."""
	for uom_name in UOMS:
		if not frappe.db.exists("UOM", uom_name):
			frappe.get_doc({"doctype": "UOM", "uom_name": uom_name}).insert(ignore_permissions=True)

	for group_name in ITEM_GROUPS:
		if not frappe.db.exists("Item Group", group_name):
			frappe.get_doc(
				{
					"doctype": "Item Group",
					"item_group_name": group_name,
					"parent_item_group": "All Item Groups",
					"is_group": 0,
				}
			).insert(ignore_permissions=True)

	gst18_template = frappe.db.get_value(
		"Item Tax Template", {"company": COMPANY, "gst_rate": 18}, "name"
	) or frappe.db.get_value("Item Tax Template", {"company": COMPANY, "name": ["like", "%18%"]}, "name")

	for item_data in _get_item_catalog():
		code = item_data["item_code"]
		wh = item_data.pop("default_warehouse", None)
		note = HSN_NOTES_MAP.get(code, "")

		if not frappe.db.exists("Item", code):
			doc = frappe.get_doc({"doctype": "Item", "custom_hsn_and_price_notes": note, **item_data})
			if wh:
				doc.append("item_defaults", {"company": COMPANY, "default_warehouse": wh})
			if gst18_template:
				doc.append("taxes", {"item_tax_template": gst18_template})
			if code in SHEET_UOM_CONVERSIONS:
				doc.append("uoms", {"uom": "Sheet", "conversion_factor": SHEET_UOM_CONVERSIONS[code]})
			doc.insert(ignore_permissions=True)
		else:
			if note and frappe.db.get_value("Item", code, "custom_hsn_and_price_notes") != note:
				frappe.db.set_value("Item", code, "custom_hsn_and_price_notes", note)
			if code == "SCRAP-SS304" and flt(frappe.db.get_value("Item", code, "valuation_rate")) != 110:
				frappe.db.set_value("Item", code, "valuation_rate", 110)
			if code in SHEET_UOM_CONVERSIONS:
				it = frappe.get_doc("Item", code)
				if not any(u.uom == "Sheet" for u in it.uoms):
					it.append("uoms", {"uom": "Sheet", "conversion_factor": SHEET_UOM_CONVERSIONS[code]})
					it.purchase_uom = "Sheet"
					it.save(ignore_permissions=True)

		if item_data.get("is_sales_item") and item_data.get("standard_rate"):
			_ensure_item_price(code, "Standard Selling", item_data["standard_rate"])
		if item_data.get("is_purchase_item") and (
			item_data.get("valuation_rate") or item_data.get("standard_rate")
		):
			buy_rate = item_data.get("valuation_rate") or item_data.get("standard_rate")
			_ensure_item_price(code, "Standard Buying", buy_rate)


def setup_workstations_and_operations():
	"""Configure Workstation Operating Component accounts, Workstations, and Operations."""
	for comp_name, acct in WOC_ACCOUNT_MAP.items():
		if frappe.db.exists("Workstation Operating Component", comp_name) and frappe.db.exists(
			"Account", acct
		):
			doc = frappe.get_doc("Workstation Operating Component", comp_name)
			if not any(row.company == COMPANY for row in doc.accounts):
				doc.append("accounts", {"company": COMPANY, "expense_account": acct})
				doc.save(ignore_permissions=True)

	for ws_name, rate, wages, elec in WORKSTATIONS:
		if not frappe.db.exists("Workstation", ws_name):
			ws = frappe.get_doc(
				{
					"doctype": "Workstation",
					"workstation_name": ws_name,
					"hour_rate": rate,
					"hour_rate_labour": rate,
					"production_capacity": 2,
				}
			)
			ws.append("workstation_costs", {"operating_component": "Wages", "operating_cost": wages})
			ws.append("workstation_costs", {"operating_component": "Electricity", "operating_cost": elec})
			ws.insert(ignore_permissions=True)
		else:
			ws = frappe.get_doc("Workstation", ws_name)
			if not ws.workstation_costs:
				ws.append("workstation_costs", {"operating_component": "Wages", "operating_cost": wages})
				ws.append("workstation_costs", {"operating_component": "Electricity", "operating_cost": elec})
				ws.save(ignore_permissions=True)

		if not frappe.db.exists("Operation", ws_name):
			frappe.get_doc(
				{
					"doctype": "Operation",
					"name": ws_name,
					"workstation": ws_name,
				}
			).insert(ignore_permissions=True)
		elif not frappe.db.get_value("Operation", ws_name, "workstation"):
			frappe.db.set_value("Operation", ws_name, "workstation", ws_name)


def _scrap_secondary_item(qty):
	return {
		"item_code": "SCRAP-SS304",
		"secondary_item_type": "Scrap",
		"uom": "Kg",
		"qty": qty,
		"stock_qty": qty,
		"conversion_factor": 1,
		"valuation_type": "Valuation Rate",
		"cost_allocation_per": 0,
		"process_loss_per": 0,
		"process_loss_qty": 0,
		"cost": 0,
		"base_cost": 0,
	}


def _ensure_default_bom(item_code, items, operations=None, secondary_items=None):
	existing = frappe.db.get_value(
		"BOM", {"item": item_code, "docstatus": 1}, ["name", "is_default"], as_dict=True
	)
	if existing:
		if not cint(existing.is_default):
			frappe.db.set_value("BOM", existing.name, "is_default", 1)
		if secondary_items:
			bom = frappe.get_doc("BOM", existing.name)
			if not bom.secondary_items:
				bom.flags.ignore_validate_update_after_submit = True
				for row in secondary_items:
					bom.append("secondary_items", dict(row))
				bom.set_secondary_items_details()
				bom.update_stock_qty()
				bom.validate_secondary_items()
				bom.save(ignore_permissions=True)
				bom.update_cost(update_parent=True, update_hour_rate=False, save=True)
			elif flt(bom.secondary_items_cost) <= 0:
				bom.update_cost(update_parent=True, update_hour_rate=False, save=True)
		return

	bom = frappe.get_doc(
		{
			"doctype": "BOM",
			"item": item_code,
			"company": COMPANY,
			"quantity": 1,
			"rm_cost_as_per": "Valuation Rate",
			"with_operations": 1 if operations else 0,
			"items": items,
			"operations": operations or [],
			"secondary_items": secondary_items or [],
		}
	)
	bom.insert(ignore_permissions=True)
	bom.submit()
	frappe.db.set_value("BOM", bom.name, "is_default", 1)


def setup_boms():
	"""Ensure all 4 submitted default BOMs exist (SFG-SP-LASER, FG-SP-01, FG-RW-01, FG-CV-01)."""
	rm_wh = f"Raw Material Store - {COMPANY_ABBR}"
	bo_wh = f"Bought-Out Parts Store - {COMPANY_ABBR}"
	cons_wh = f"Consumables - {COMPANY_ABBR}"
	wip_wh = f"Work In Progress - {COMPANY_ABBR}"

	_ensure_default_bom(
		item_code="SFG-SP-LASER",
		items=[
			{"item_code": "RM-SS304-SH-3MM", "qty": 100, "uom": "Kg", "source_warehouse": rm_wh},
		],
		secondary_items=[_scrap_secondary_item(8)],
	)

	_ensure_default_bom(
		item_code="FG-SP-01",
		items=[
			{"item_code": "SFG-SP-LASER", "qty": 1, "uom": "Set", "source_warehouse": wip_wh},
			{"item_code": "RM-SS304-SH-3MM", "qty": 80, "uom": "Kg", "source_warehouse": rm_wh},
			{"item_code": "RM-SS304-PIPE-50", "qty": 40, "uom": "Kg", "source_warehouse": rm_wh},
			{"item_code": "RM-SS304-ANG-50", "qty": 60, "uom": "Kg", "source_warehouse": rm_wh},
			{"item_code": "BO-MOT-5HP", "qty": 1, "uom": "Nos", "source_warehouse": bo_wh},
			{"item_code": "BO-GB-01", "qty": 1, "uom": "Nos", "source_warehouse": bo_wh},
			{"item_code": "BO-BRG-6206", "qty": 4, "uom": "Nos", "source_warehouse": bo_wh},
			{"item_code": "CONS-WELD-SS", "qty": 5, "uom": "Kg", "source_warehouse": cons_wh},
			{"item_code": "CONS-ARGON", "qty": 1, "uom": "Nos", "source_warehouse": cons_wh},
			{"item_code": "CONS-DISC", "qty": 12, "uom": "Nos", "source_warehouse": cons_wh},
			{"item_code": "CONS-POLISH", "qty": 2, "uom": "Kg", "source_warehouse": cons_wh},
		],
		operations=[
			{"operation": "Cutting", "workstation": "Cutting", "time_in_mins": 480},
			{"operation": "Bending/Rolling", "workstation": "Bending/Rolling", "time_in_mins": 360},
			{"operation": "Welding", "workstation": "Welding", "time_in_mins": 1440},
			{"operation": "Assembly", "workstation": "Assembly", "time_in_mins": 600},
			{"operation": "Polishing", "workstation": "Polishing", "time_in_mins": 480},
			{"operation": "Testing", "workstation": "Testing", "time_in_mins": 240},
		],
		secondary_items=[_scrap_secondary_item(14.4)],
	)

	_ensure_default_bom(
		item_code="FG-RW-01",
		items=[
			{"item_code": "RM-SS304-SH-3MM", "qty": 240, "uom": "Kg", "source_warehouse": rm_wh},
			{"item_code": "RM-SS304-SH-2MM", "qty": 120, "uom": "Kg", "source_warehouse": rm_wh},
			{"item_code": "RM-SS304-PIPE-50", "qty": 65, "uom": "Kg", "source_warehouse": rm_wh},
			{"item_code": "RM-SS304-ANG-50", "qty": 90, "uom": "Kg", "source_warehouse": rm_wh},
			{"item_code": "RM-MS-CH-100", "qty": 110, "uom": "Kg", "source_warehouse": rm_wh},
			{"item_code": "BO-MOT-5HP", "qty": 1, "uom": "Nos", "source_warehouse": bo_wh},
			{"item_code": "BO-GB-01", "qty": 1, "uom": "Nos", "source_warehouse": bo_wh},
			{"item_code": "BO-PUMP-2HP", "qty": 1, "uom": "Nos", "source_warehouse": bo_wh},
			{"item_code": "BO-BRG-6206", "qty": 4, "uom": "Nos", "source_warehouse": bo_wh},
			{"item_code": "CONS-WELD-SS", "qty": 8, "uom": "Kg", "source_warehouse": cons_wh},
			{"item_code": "CONS-ARGON", "qty": 2, "uom": "Nos", "source_warehouse": cons_wh},
			{"item_code": "CONS-DISC", "qty": 16, "uom": "Nos", "source_warehouse": cons_wh},
			{"item_code": "CONS-POLISH", "qty": 3, "uom": "Kg", "source_warehouse": cons_wh},
		],
		operations=[
			{"operation": "Cutting", "workstation": "Cutting", "time_in_mins": 600},
			{"operation": "Bending/Rolling", "workstation": "Bending/Rolling", "time_in_mins": 480},
			{"operation": "Welding", "workstation": "Welding", "time_in_mins": 1800},
			{"operation": "Assembly", "workstation": "Assembly", "time_in_mins": 720},
			{"operation": "Polishing", "workstation": "Polishing", "time_in_mins": 600},
			{"operation": "Testing", "workstation": "Testing", "time_in_mins": 300},
		],
		secondary_items=[_scrap_secondary_item(28.8)],
	)

	_ensure_default_bom(
		item_code="FG-CV-01",
		items=[
			{"item_code": "RM-SS304-SH-2MM", "qty": 12, "uom": "Kg", "source_warehouse": rm_wh},
			{"item_code": "RM-SS304-ANG-50", "qty": 8, "uom": "Kg", "source_warehouse": rm_wh},
			{"item_code": "BO-BELT-01", "qty": 2.1, "uom": "Meter", "source_warehouse": bo_wh},
			{"item_code": "BO-BRG-6206", "qty": 1, "uom": "Nos", "source_warehouse": bo_wh},
			{"item_code": "CONS-WELD-SS", "qty": 0.5, "uom": "Kg", "source_warehouse": cons_wh},
		],
		operations=[
			{"operation": "Cutting", "workstation": "Cutting", "time_in_mins": 60},
			{"operation": "Welding", "workstation": "Welding", "time_in_mins": 120},
			{"operation": "Assembly", "workstation": "Assembly", "time_in_mins": 90},
			{"operation": "Testing", "workstation": "Testing", "time_in_mins": 30},
		],
		secondary_items=[_scrap_secondary_item(1.0)],
	)


def setup_reports():
	"""Disable Prepared Report on Stock Balance so live stock rows return immediately."""
	if frappe.db.exists("Report", "Stock Balance"):
		if cint(frappe.db.get_value("Report", "Stock Balance", "prepared_report")) != 0:
			frappe.db.set_value("Report", "Stock Balance", "prepared_report", 0)
	for pr_name in frappe.get_all("Prepared Report", filters={"report_name": "Stock Balance"}, pluck="name"):
		frappe.delete_doc("Prepared Report", pr_name, ignore_permissions=True, force=True)


def setup_sales_person_and_crm_terms():
	"""Ensure service technician Sales Person, UTM Sources, and 40/50/10 Payment Terms exist."""
	sp_name = "Selvam - Service Technician"
	if not frappe.db.exists("Sales Person", sp_name):
		parent_sp = "Sales Team"
		if not frappe.db.exists("Sales Person", parent_sp):
			parent_sp = frappe.db.get_value("Sales Person", {"is_group": 1}, "name")
		doc_data = {
			"doctype": "Sales Person",
			"sales_person_name": sp_name,
			"is_group": 0,
		}
		if parent_sp:
			doc_data["parent_sales_person"] = parent_sp
		frappe.get_doc(doc_data).insert(ignore_permissions=True)

	for src in UTM_SOURCES:
		if not frappe.db.exists("UTM Source", src):
			frappe.get_doc({"doctype": "UTM Source", "name": src}).insert(ignore_permissions=True)

	terms = (
		("40% Advance with Order", 40, "Advance on Order Confirmation", 0),
		("50% Before Dispatch", 50, "Payment prior to dispatch after factory trial", 30),
		("10% After Installation", 10, "Balance on installation & commissioning at mill", 45),
	)
	for term_name, portion, desc, days in terms:
		if not frappe.db.exists("Payment Term", term_name):
			frappe.get_doc(
				{
					"doctype": "Payment Term",
					"payment_term_name": term_name,
					"invoice_portion": portion,
					"due_date_based_on": "Day(s) after invoice date",
					"credit_days": days,
					"description": desc,
				}
			).insert(ignore_permissions=True)

	tpl_name = "Machinery Standard"
	if not frappe.db.exists("Payment Terms Template", tpl_name):
		frappe.get_doc(
			{
				"doctype": "Payment Terms Template",
				"template_name": tpl_name,
				"allocate_payment_based_on_payment_terms": 1,
				"terms": [
					{
						"payment_term": "40% Advance with Order",
						"invoice_portion": 40,
						"credit_days": 0,
						"description": "40% Advance with Order",
					},
					{
						"payment_term": "50% Before Dispatch",
						"invoice_portion": 50,
						"credit_days": 30,
						"description": "50% Before Dispatch",
					},
					{
						"payment_term": "10% After Installation",
						"invoice_portion": 10,
						"credit_days": 45,
						"description": "10% After Installation",
					},
				],
			}
		).insert(ignore_permissions=True)


def setup_quotation_print_format():
	"""Ensure SM Industries Quotation Print Format and default Property Setter exist."""
	if not frappe.db.exists("Print Format", QUOTATION_PRINT_FORMAT):
		frappe.get_doc(
			{
				"doctype": "Print Format",
				"name": QUOTATION_PRINT_FORMAT,
				"doc_type": "Quotation",
				"module": "Selling",
				"standard": "No",
				"custom_format": 1,
				"print_format_type": "Jinja",
				"html": QUOTATION_PRINT_HTML,
				"disabled": 0,
			}
		).insert(ignore_permissions=True)

	if not frappe.db.exists("Property Setter", "Quotation-main-default_print_format"):
		frappe.make_property_setter(
			{
				"doctype": "Quotation",
				"doctype_or_field": "DocType",
				"property": "default_print_format",
				"value": QUOTATION_PRINT_FORMAT,
				"property_type": "Data",
			}
		)


def _build_workspace_layout(dash_name, card_names):
	"""Build Workspace content blocks, shortcut definitions, and number card links."""
	content = [
		{
			"id": "sm_hdr_1",
			"type": "header",
			"data": {
				"text": '<span class="h4"><b>S M Industries — Rasipuram (Overview)</b></span>',
				"col": 12,
			},
		},
	]
	card_cols = {
		"Open Leads": 4,
		"Open Sales Orders": 4,
		"Pending Receivables": 4,
		"Machines in Production": 6,
		"Open Service Calls": 6,
	}
	number_cards = []
	for idx, card_name in enumerate(
		("Open Leads", "Open Sales Orders", "Pending Receivables", "Machines in Production", "Open Service Calls"),
		start=1,
	):
		if card_name in card_names:
			content.append(
				{
					"id": f"sm_nc_{idx}",
					"type": "number_card",
					"data": {"number_card_name": card_name, "col": card_cols.get(card_name, 4)},
				}
			)
			number_cards.append({"number_card_name": card_name, "label": card_name})

	sections = [
		(
			"sm_hdr_2",
			"CRM &amp; Order-to-Cash",
			[
				{"label": "Lead (IndiaMART)", "type": "DocType", "link_to": "Lead", "color": "Green", "col": 3},
				{"label": "Opportunity", "type": "DocType", "link_to": "Opportunity", "color": "Blue", "col": 3},
				{"label": "Quotations", "type": "DocType", "link_to": "Quotation", "color": "Blue", "col": 3},
				{"label": "Sales Orders", "type": "DocType", "link_to": "Sales Order", "color": "Blue", "col": 3},
			],
		),
		(
			"sm_hdr_3",
			"Manufacturing &amp; Shop Floor",
			[
				{"label": "Production Plan", "type": "DocType", "link_to": "Production Plan", "color": "Orange", "col": 3},
				{"label": "Work Orders", "type": "DocType", "link_to": "Work Order", "color": "Orange", "col": 3},
				{"label": "Job Cards", "type": "DocType", "link_to": "Job Card", "color": "Orange", "col": 3},
				{
					"label": "Subcontracting Orders",
					"type": "DocType",
					"link_to": "Subcontracting Order",
					"color": "Orange",
					"col": 3,
				},
				{"label": "BOMs & Costing", "type": "DocType", "link_to": "BOM", "color": "Yellow", "col": 3},
			],
		),
		(
			"sm_hdr_4",
			"Dispatch, Billing, Projects &amp; Service",
			[
				{
					"label": "Delivery Notes & e-Way Bill",
					"type": "DocType",
					"link_to": "Delivery Note",
					"color": "Cyan",
					"col": 3,
				},
				{"label": "Sales Invoices (GST)", "type": "DocType", "link_to": "Sales Invoice", "color": "Green", "col": 3},
				{"label": "Projects", "type": "DocType", "link_to": "Project", "color": "Blue", "col": 3},
				{"label": "Warranty Claims", "type": "DocType", "link_to": "Warranty Claim", "color": "Purple", "col": 3},
				{
					"label": "Maintenance Schedule",
					"type": "DocType",
					"link_to": "Maintenance Schedule",
					"color": "Purple",
					"col": 3,
				},
				{
					"label": "Maintenance Visit",
					"type": "DocType",
					"link_to": "Maintenance Visit",
					"color": "Purple",
					"col": 3,
				},
			],
		),
		(
			"sm_hdr_5",
			"Dashboards &amp; Key Reports",
			[
				{"label": "Owner Dashboard", "type": "Dashboard", "link_to": dash_name, "color": "Blue", "col": 4},
				{"label": "Accounts Receivable", "type": "Report", "link_to": "Accounts Receivable", "color": "Red", "col": 4},
				{"label": "Sales Register", "type": "Report", "link_to": "Sales Register", "color": "Green", "col": 4},
				{"label": "GST Sales Register", "type": "Report", "link_to": "GST Sales Register", "color": "Green", "col": 4},
				{"label": "Stock Balance", "type": "Report", "link_to": "Stock Balance", "color": "Yellow", "col": 4},
			],
		),
	]

	shortcuts = []
	sc_idx = 1
	for hdr_id, hdr_title, items in sections:
		content.append(
			{
				"id": hdr_id,
				"type": "header",
				"data": {"text": f'<span class="h4"><b>{hdr_title}</b></span>', "col": 12},
			}
		)
		for entry in items:
			if entry["type"] == "Report" and not frappe.db.exists("Report", entry["link_to"]):
				continue
			if entry["type"] == "DocType" and not frappe.db.exists("DocType", entry["link_to"]):
				continue
			col = entry.pop("col", 3)
			content.append(
				{
					"id": f"sm_sc_{sc_idx}",
					"type": "shortcut",
					"data": {"shortcut_name": entry["label"], "col": col},
				}
			)
			shortcuts.append(entry)
			sc_idx += 1

	return content, shortcuts, number_cards


def setup_dashboard_and_workspace():
	"""Ensure Number Cards, Owner Dashboard, and S M Industries Workspace exist."""
	cards = (
		{
			"label": "Open Sales Orders",
			"document_type": "Sales Order",
			"function": "Count",
			"filters_json": json.dumps(
				[
					["Sales Order", "docstatus", "=", 1],
					["Sales Order", "status", "not in", ["Completed", "Closed", "Cancelled"]],
				]
			),
			"color": "#2490EF",
		},
		{
			"label": "Pending Receivables",
			"document_type": "Sales Invoice",
			"function": "Sum",
			"aggregate_function_based_on": "outstanding_amount",
			"filters_json": json.dumps(
				[
					["Sales Invoice", "docstatus", "=", 1],
					["Sales Invoice", "outstanding_amount", ">", 0],
				]
			),
			"color": "#EC645E",
		},
		{
			"label": "Machines in Production",
			"document_type": "Work Order",
			"function": "Count",
			"filters_json": json.dumps(
				[
					["Work Order", "docstatus", "=", 1],
					["Work Order", "status", "in", ["Not Started", "In Process"]],
				]
			),
			"color": "#F59E0B",
		},
		{
			"label": "Open Service Calls",
			"document_type": "Warranty Claim",
			"function": "Count",
			"filters_json": json.dumps(
				[
					["Warranty Claim", "status", "in", ["Open", "Work In Progress"]],
				]
			),
			"color": "#8B5CF6",
		},
		{
			"label": "Open Leads",
			"document_type": "Lead",
			"function": "Count",
			"filters_json": json.dumps(
				[
					["Lead", "status", "in", ["Lead", "Open", "Replied"]],
				]
			),
			"color": "#10B981",
		},
	)

	card_names = []
	for card in cards:
		if not frappe.db.exists("Number Card", card["label"]):
			doc = frappe.get_doc(
				{
					"doctype": "Number Card",
					"is_public": 1,
					"is_standard": 0,
					"type": "Document Type",
					"show_percentage_stats": 0,
					**card,
				}
			)
			doc.insert(ignore_permissions=True)
			card_names.append(doc.name)
		else:
			card_names.append(card["label"])

	dash_name = "S M Industries Owner"
	if not frappe.db.exists("Dashboard", dash_name):
		dash = frappe.get_doc(
			{
				"doctype": "Dashboard",
				"dashboard_name": dash_name,
				"module": "Cust Sm Erp",
				"is_default": 0,
				"is_standard": 0,
				"cards": [{"card": name} for name in card_names],
			}
		)
		for chart_name in ("Outgoing Bills (Sales Invoice)", "Work Order Summary"):
			if frappe.db.exists("Dashboard Chart", chart_name):
				dash.append("charts", {"chart": chart_name, "width": "Half"})
		dash.insert(ignore_permissions=True)
	else:
		dash = frappe.get_doc("Dashboard", dash_name)
		dirty = False
		if dash.module != "Cust Sm Erp":
			dash.module = "Cust Sm Erp"
			dirty = True
		if cint(dash.is_default) != 0:
			dash.is_default = 0
			dirty = True
		existing_cards = {row.card for row in dash.cards}
		for name in card_names:
			if name not in existing_cards:
				dash.append("cards", {"card": name})
				dirty = True
		if dirty:
			dash.save(ignore_permissions=True)

	ws_name = "S M Industries"
	content, shortcuts, number_cards = _build_workspace_layout(dash_name, card_names)
	if not frappe.db.exists("Workspace", ws_name):
		ws = frappe.new_doc("Workspace")
	else:
		ws = frappe.get_doc("Workspace", ws_name)

	ws.title = ws_name
	ws.label = ws_name
	ws.public = 1
	ws.is_hidden = 0
	ws.module = "Cust Sm Erp"
	ws.icon = "organization"
	ws.sequence_id = 0.5
	ws.content = json.dumps(content)
	ws.set("shortcuts", shortcuts)
	ws.set("number_cards", number_cards)
	ws.flags.with_module = True
	ws.save(ignore_permissions=True)


def setup_indiamart_settings():
	"""Ensure Single DocType IndiaMART Settings is initialized for the demo."""
	if not frappe.db.exists("DocType", "IndiaMART Settings"):
		return
	doc = frappe.get_single("IndiaMART Settings")
	doc.enabled = 1
	doc.webhook_url = frappe.utils.get_url("/api/method/cust_sm_erp.indiamart.push_lead")
	if not doc.sync_interval_mins:
		doc.sync_interval_mins = 15
	if not doc.last_sync_status:
		doc.last_sync_status = (
			"Push Webhook ready; enter IndiaMART CRM Pull API Key for automatic 15-min sync, "
			"or click 'Simulate Sample IndiaMART Lead' for the live demo."
		)
	doc.save(ignore_permissions=True)


def setup_sidebar_and_dock():
	"""Create Sidebar and Dock for cust_sm_erp so it has its own icon and left rail."""
	prev_in_import = frappe.flags.in_import
	frappe.flags.in_import = True
	try:
		_create_sidebar_and_dock()
	finally:
		frappe.flags.in_import = prev_in_import


def _append_sidebar_section(items, label, icon="layers", keep_closed=0):
	items.append(
		{
			"type": "Section Break",
			"label": label,
			"icon": icon,
			"child": 0,
			"indent": 1,
			"collapsible": 1,
			"keep_closed": keep_closed,
		}
	)


def _append_sidebar_link(items, link_type, link_to, label=None, icon=None, child=0):
	if link_type in ("DocType", "Report") and not frappe.db.exists(link_type, link_to):
		return
	items.append(
		{
			"type": "Link",
			"link_type": link_type,
			"link_to": link_to,
			"label": label or link_to,
			"icon": icon,
			"child": child,
			"indent": 0,
		}
	)


def _upsert_sidebar(name, title, header_icon, items):
	if not frappe.db.exists("Sidebar", name):
		sidebar = frappe.new_doc("Sidebar")
		sidebar.name = name
	else:
		sidebar = frappe.get_doc("Sidebar", name)

	sidebar.title = title
	sidebar.app = "cust_sm_erp"
	sidebar.module = "Cust Sm Erp"
	sidebar.header_icon = header_icon
	sidebar.standard = 0
	sidebar.set("items", [])
	for s_item in items:
		sidebar.append("items", s_item)
	sidebar.save(ignore_permissions=True)


def _create_sidebar_and_dock():
	# 1. Home & Owner Dashboard
	home_items = []
	_append_sidebar_link(home_items, "Workspace", "S M Industries", label="S M Industries", icon="house")
	_append_sidebar_link(
		home_items, "Dashboard", "S M Industries Owner", label="Owner Dashboard", icon="chart-column"
	)
	_append_sidebar_link(
		home_items, "DocType", "IndiaMART Settings", label="IndiaMART Integration", icon="handshake"
	)
	_upsert_sidebar("S M Industries", "S M Industries", "factory-duotone", home_items)

	# 2. Selling & CRM
	selling_items = []
	for doctype, label, icon in (
		("Lead", "Lead (IndiaMART)", "users-round"),
		("Opportunity", "Opportunity", "lightbulb"),
		("Quotation", "Quotation", "file-text"),
		("Sales Order", "Sales Order", "shopping-cart"),
		("Delivery Note", "Delivery Note", "truck"),
		("Customer", "Customer", "user-round"),
		("IndiaMART Settings", "IndiaMART Sync", "handshake"),
	):
		_append_sidebar_link(selling_items, "DocType", doctype, label=label, icon=icon)
	_append_sidebar_section(selling_items, "Masters & Terms", icon="sliders-horizontal", keep_closed=1)
	for doctype, icon in (
		("Payment Terms Template", "tags"),
		("Payment Term", "coins"),
		("UTM Source", "map-pin"),
		("Address", "map-pin"),
		("Contact", "contact"),
	):
		_append_sidebar_link(selling_items, "DocType", doctype, icon=icon, child=1)
	_upsert_sidebar("SM Selling", "Selling & CRM", "storefront-duotone", selling_items)

	# 3. Buying
	buying_items = []
	for doctype, icon in (
		("Material Request", "clipboard-list"),
		("Purchase Order", "shopping-bag"),
		("Purchase Receipt", "package-check"),
		("Purchase Invoice", "receipt-text"),
		("Supplier", "truck"),
	):
		_append_sidebar_link(buying_items, "DocType", doctype, icon=icon)
	_upsert_sidebar("SM Buying", "Buying & Suppliers", "shopping-cart-duotone", buying_items)

	# 4. Stock & Stores
	stock_items = []
	for doctype, icon in (
		("Item", "package"),
		("Item Group", "boxes"),
		("Warehouse", "warehouse"),
		("Stock Entry", "arrow-left-right"),
		("Serial No", "barcode"),
	):
		_append_sidebar_link(stock_items, "DocType", doctype, icon=icon)
	_append_sidebar_section(stock_items, "Reports", icon="sheet")
	_append_sidebar_link(stock_items, "Report", "Stock Balance", icon="table", child=1)
	_upsert_sidebar("SM Stock", "Stock & Stores", "shelf-rack-duotone", stock_items)

	# 5. Manufacturing & Subcontracting
	mfg_items = []
	for doctype, icon in (
		("BOM", "list-tree"),
		("Production Plan", "calendar-check"),
		("Work Order", "factory"),
		("Job Card", "clipboard-check"),
		("Subcontracting Order", "handshake"),
		("Subcontracting Receipt", "package-check"),
	):
		_append_sidebar_link(mfg_items, "DocType", doctype, icon=icon)
	_append_sidebar_section(mfg_items, "Reports", icon="sheet")
	if frappe.db.exists("Report", "BOM Stock Report"):
		_append_sidebar_link(mfg_items, "Report", "BOM Stock Report", icon="table", child=1)
	if frappe.db.exists("Report", "Production Analytics"):
		_append_sidebar_link(mfg_items, "Report", "Production Analytics", icon="chart-line", child=1)
	_append_sidebar_section(mfg_items, "Shop Floor Setup", icon="wrench", keep_closed=1)
	for doctype, icon in (("Workstation", "cog"), ("Operation", "sliders-horizontal")):
		_append_sidebar_link(mfg_items, "DocType", doctype, icon=icon, child=1)
	_upsert_sidebar("SM Manufacturing", "Production & BOM", "automation-cycle-duotone", mfg_items)

	# 6. Accounts & GST
	acc_items = []
	for doctype, icon in (
		("Sales Invoice", "receipt-text"),
		("Purchase Invoice", "file-spreadsheet"),
		("Payment Entry", "banknote"),
		("Journal Entry", "book-open"),
	):
		_append_sidebar_link(acc_items, "DocType", doctype, icon=icon)
	_append_sidebar_section(acc_items, "GST & Compliance", icon="shield-check")
	for doctype, icon in (("GST Return Log", "file-badge"), ("e-Waybill Log", "truck")):
		_append_sidebar_link(acc_items, "DocType", doctype, icon=icon, child=1)
	_append_sidebar_section(acc_items, "Reports", icon="sheet")
	for report_name in (
		"Accounts Receivable",
		"Sales Register",
		"GST Sales Register",
		"HSN-wise-summary of outward supplies",
	):
		_append_sidebar_link(acc_items, "Report", report_name, icon="table", child=1)
	_upsert_sidebar("SM Accounts", "Accounts & GST", "calculator-duotone", acc_items)

	# 7. Projects (Installation)
	proj_items = []
	for doctype, icon in (("Project", "folder-kanban"), ("Task", "list-checks")):
		_append_sidebar_link(proj_items, "DocType", doctype, icon=icon)
	_upsert_sidebar("SM Projects", "Installation Projects", "gantt-chart-duotone", proj_items)

	# 8. After-Sales & AMC
	service_items = []
	for doctype, icon in (
		("Warranty Claim", "grid-2x2-check"),
		("Maintenance Schedule", "calendar-days"),
		("Maintenance Visit", "calendar-check-2"),
		("Serial No", "barcode"),
		("Sales Person", "user-check"),
	):
		_append_sidebar_link(service_items, "DocType", doctype, icon=icon)
	_upsert_sidebar("SM Service", "Warranty & Service", "headset", service_items)

	# 9. Company & Setup
	setup_items = []
	for doctype, icon in (
		("Company", "building-2"),
		("Letter Head", "file-badge"),
		("Print Format", "printer"),
		("Note", "notebook-text"),
	):
		_append_sidebar_link(setup_items, "DocType", doctype, icon=icon)
	_upsert_sidebar("SM Setup", "Company Setup", "sliders-duotone", setup_items)

	dock_name = "cust_sm_erp"
	if not frappe.db.exists("Dock", dock_name):
		dock = frappe.new_doc("Dock")
		dock.name = dock_name
	else:
		dock = frappe.get_doc("Dock", dock_name)

	dock.app = "cust_sm_erp"
	dock.standard = 1
	dock.user = ""
	dock.set("items", [])
	dock_entries = [
		("Home", "S M Industries", "factory-soft"),
		("Selling & CRM", "SM Selling", "storefront-soft"),
		("Buying & Suppliers", "SM Buying", "shopping-cart-soft"),
		("Stock & Stores", "SM Stock", "shelf-rack-soft"),
		("Production & BOM", "SM Manufacturing", "automation-cycle-soft"),
		("Accounts & GST", "SM Accounts", "calculator-soft"),
		("Installation Projects", "SM Projects", "gantt-chart-soft"),
		("Warranty & Service", "SM Service", "headset-soft"),
		("Company Setup", "SM Setup", "sliders-soft"),
	]
	for title, link_to, icon in dock_entries:
		dock.append(
			"items",
			{
				"link_type": "Sidebar",
				"link_to": link_to,
				"title": title,
				"icon": icon,
				"hidden": 0,
				"added": 0,
			},
		)
	dock.save(ignore_permissions=True)


def hide_unused_workspaces():
	"""Hide unused workspaces so the owner navigation stays focused."""
	for ws_name in HIDDEN_WORKSPACES:
		if frappe.db.exists("Workspace", ws_name) and not cint(
			frappe.db.get_value("Workspace", ws_name, "is_hidden")
		):
			frappe.db.set_value("Workspace", ws_name, "is_hidden", 1)
