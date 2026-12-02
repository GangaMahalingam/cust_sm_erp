import frappe
from frappe.contacts.doctype.address.address import get_address_display
from frappe.utils import add_days, add_to_date, flt
from frappe.utils.password import update_password

COMPANY = "S M Industries"
COST_CENTER = "Main - SMI"
DEMO_USER_EMAIL = "sekar@smindustries-demo.in"
DEFAULT_BANK_ACCOUNT = "HDFC Bank - Rasipuram - SMI"

CUSTOMERS = [
    ("Sri Murugan Sago Factory", "Attur", "Salem", "636102", "33AABCM1122K1Z", "9842211220", "murugansago@example.in", "Mr. Palanisamy"),
    ("Lakshmi Starch & Sago Mills", "Salem", "Salem", "636004", "33AABCL2233M1Z", "9842733445", "lakshmistarch@example.in", "Mr. Natarajan"),
    ("Annai Javvarisi Industries", "Namakkal", "Namakkal", "637001", "33AABCA3344N1Z", "9443155667", "annaijavvarisi@example.in", "Mr. Selvam"),
    ("Kaveri Tapioca Products", "Rasipuram", "Namakkal", "637408", "33AABCK4455P1Z", "9842977889", "kaveritapioca@example.in", "Mr. Karthikeyan"),
    ("Sakthi Sago Works", "Dharmapuri", "Dharmapuri", "636701", "33AABCS5566Q1Z", "9443399001", "sakthisago@example.in", "Mr. Velusamy"),
]

SUPPLIERS = [
    ("Salem Stainless Steel Traders", "Raw Material", "Salem", "Salem", "636001", "33AABCS7788R1Z", "9842144550", "salemsteel@example.in"),
    ("Coimbatore Motors & Drives", "Electrical", "Coimbatore", "Coimbatore", "641018", "33AABCC8899S1Z", "9843055661", "cbemotors@example.in"),
    ("Kovai Laser Cutting Works", "Services", "Coimbatore", "Coimbatore", "641006", "33AABCK9900T1Z", "9843266772", "kovailaser@example.in"),
    ("Rasipuram Hardware & Consumables", "Hardware", "Rasipuram", "Namakkal", "637408", "33AABCR1011U1Z", "9443577883", "rasipuramhw@example.in"),
]

PAYMENT_TERMS = [
    ("40% Advance with Order", 40, "Advance on Order Confirmation", 0),
    ("50% Before Dispatch", 50, "Payment prior to dispatch after factory trial", 30),
    ("10% After Installation", 10, "Balance on installation & commissioning at mill", 45),
]

WOC_ACCOUNT_MAP = {
    "Wages": "Salary - SMI",
    "Electricity": "Utility Expenses - SMI",
    "Rent": "Office Rent - SMI",
    "Consumables": "Expenses Included In Valuation - SMI",
}

REMOVED_DEMO_USER_ROLES = {
    "Workspace Manager",
    "Website Manager",
    "HR Manager",
    "HR User",
    "Academics User",
    "Quality Manager",
    "Fleet Manager",
    "Flow User",
    "Studio User",
    "Script Manager",
}

DEMO_USER_BUSINESS_ROLES = [
    "System Manager",
    "Manufacturing Manager",
    "Manufacturing User",
    "Sales Manager",
    "Sales User",
    "Purchase Manager",
    "Purchase User",
    "Stock Manager",
    "Stock User",
    "Accounts Manager",
    "Accounts User",
    "Projects Manager",
    "Projects User",
    "Maintenance Manager",
    "Maintenance User",
    "Support Team",
]


def _commit_if_not_testing() -> None:
    if not frappe.flags.in_test:
        frappe.db.commit()


def compute_gstin(prefix14: str) -> str:
    """Compute a valid 15-character GSTIN from a 14-character prefix."""
    chars = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ"
    mod = len(chars)
    factor = 1
    total = 0
    for ch in prefix14:
        d = factor * chars.find(ch)
        d = (d // mod) + (d % mod)
        total += d
        factor = 2 if factor == 1 else 1
    check = chars[(mod - (total % mod)) % mod]
    return prefix14 + check


def _get_bank_account() -> str:
    if frappe.db.exists("Account", DEFAULT_BANK_ACCOUNT):
        return DEFAULT_BANK_ACCOUNT
    return frappe.db.get_value("Account", {"company": COMPANY, "account_type": "Bank", "is_group": 0}, "name")


def _get_cash_account() -> str:
    if frappe.db.exists("Account", "Cash - SMI"):
        return "Cash - SMI"
    return frappe.db.get_value("Account", {"company": COMPANY, "account_type": "Cash", "is_group": 0}, "name")


def _set_gst_taxes(doc, tax_template_name: str) -> None:
    is_sales = doc.doctype in ("Quotation", "Sales Order", "Delivery Note", "Sales Invoice")
    template_doctype = "Sales Taxes and Charges Template" if is_sales else "Purchase Taxes and Charges Template"
    if not frappe.db.exists(template_doctype, tax_template_name):
        return
    doc.taxes_and_charges = tax_template_name
    doc.taxes = []
    tpl = frappe.get_doc(template_doctype, tax_template_name)
    for row in tpl.taxes:
        doc.append(
            "taxes",
            {
                "charge_type": row.charge_type,
                "account_head": row.account_head,
                "description": row.description,
                "rate": row.rate,
                "cost_center": COST_CENTER,
            },
        )


def _resolve_b2b_gst_fields(customer: str) -> dict:
    cust_addr = (
        frappe.db.get_value("Customer", customer, "customer_primary_address")
        or frappe.db.get_value("Address", {"address_title": customer}, "name")
        or f"{customer}-Billing"
    )
    comp_addr = (
        frappe.db.get_value(
            "Address",
            {"address_title": ["like", f"{COMPANY}%"], "is_your_company_address": 1},
            "name",
        )
        or (
            "S M Industries - Rasipuram-Billing"
            if frappe.db.exists("Address", "S M Industries - Rasipuram-Billing")
            else None
        )
    )
    cust_gstin = frappe.db.get_value("Customer", customer, "gstin") or frappe.db.get_value(
        "Address", cust_addr, "gstin"
    )
    comp_gstin = frappe.db.get_value("Company", COMPANY, "gstin")
    addr_display = get_address_display(cust_addr) if cust_addr and frappe.db.exists("Address", cust_addr) else None
    return {
        "customer_address": cust_addr,
        "shipping_address_name": cust_addr,
        "address_display": addr_display,
        "shipping_address": addr_display,
        "company_address": comp_addr,
        "billing_address_gstin": cust_gstin,
        "company_gstin": comp_gstin,
        "gst_category": "Registered Regular",
        "place_of_supply": "33-Tamil Nadu",
    }


def _apply_b2b_gst_details(doc, customer: str, tax_template_name: str = "Output GST In-state - SMI") -> None:
    """Populate and verify B2B customer address, GSTIN, gst_category, and GST taxes before insert."""
    if doc.doctype == "Quotation":
        doc.quotation_to = "Customer"
        doc.party_name = customer
        doc.customer_name = customer
    else:
        doc.customer = customer

    doc.set_missing_values()

    fields = _resolve_b2b_gst_fields(customer)
    for fieldname, value in fields.items():
        if value and doc.meta.has_field(fieldname):
            doc.set(fieldname, value)

    _set_gst_taxes(doc, tax_template_name)

    for required in ("customer_address", "billing_address_gstin", "company_gstin"):
        if not doc.get(required):
            frappe.throw(f"Missing {required} on {doc.doctype} for {customer}")
    if doc.get("gst_category") != "Registered Regular":
        frappe.throw(f"Expected gst_category='Registered Regular' on {doc.doctype} for {customer}")


def _repair_b2b_sales_doc(doctype: str, name: str, customer: str) -> None:
    """Idempotently repair B2B address/GST fields on an existing sales document."""
    fields = _resolve_b2b_gst_fields(customer)
    existing = frappe.db.get_value(doctype, name, list(fields.keys()), as_dict=True) or {}
    updates = {
        k: v
        for k, v in fields.items()
        if v and existing.get(k) != v
    }
    if updates:
        frappe.db.set_value(doctype, name, updates, update_modified=False)


def _allocate_references(pe, target_amount: float) -> None:
    remaining = flt(target_amount, 2)
    kept = []
    for ref in pe.references:
        if remaining <= 0:
            break
        avail = flt(ref.outstanding_amount or ref.allocated_amount, 2)
        alloc = min(remaining, avail)
        if alloc > 0:
            ref.allocated_amount = alloc
            kept.append(ref)
            remaining = flt(remaining - alloc, 2)
    pe.set("references", kept)


def _make_payment_entry(doctype: str, docname: str, amount: float, posting_date: str, reference_no: str, remarks: str):
    from erpnext.accounts.doctype.payment_entry.payment_entry import get_payment_entry

    pe = get_payment_entry(doctype, docname)
    amt = flt(amount, 2)
    pe.posting_date = posting_date
    pe.mode_of_payment = "Wire Transfer"
    pe.paid_to = _get_bank_account()
    pe.paid_amount = amt
    pe.received_amount = amt
    pe.reference_no = reference_no
    pe.reference_date = posting_date
    pe.remarks = remarks
    _allocate_references(pe, amt)
    pe.insert(ignore_permissions=True)
    pe.submit()
    return pe


def _ensure_woc_accounts() -> None:
    if frappe.db.exists("Account", "Expenses Included In Valuation - SMI"):
        frappe.db.set_value("Company", COMPANY, "default_operating_cost_account", "Expenses Included In Valuation - SMI")
    for comp_name, acct in WOC_ACCOUNT_MAP.items():
        if frappe.db.exists("Workstation Operating Component", comp_name) and frappe.db.exists("Account", acct):
            doc = frappe.get_doc("Workstation Operating Component", comp_name)
            if not any(r.company == COMPANY for r in doc.accounts):
                doc.append("accounts", {"company": COMPANY, "expense_account": acct})
                doc.save(ignore_permissions=True)


def _ensure_sales_person(name: str = "Selvam - Service Technician") -> str:
    if not frappe.db.exists("Sales Person", name):
        parent = "Sales Team" if frappe.db.exists("Sales Person", "Sales Team") else frappe.db.get_value(
            "Sales Person", {"is_group": 1}, "name"
        )
        frappe.get_doc(
            {
                "doctype": "Sales Person",
                "sales_person_name": name,
                "parent_sales_person": parent,
                "is_group": 0,
            }
        ).insert(ignore_permissions=True)
    return name


def _ensure_crm_and_payment_terms() -> None:
    for src in ("IndiaMART", "Referral", "Phone", "Exhibition"):
        if not frappe.db.exists("UTM Source", src):
            frappe.get_doc({"doctype": "UTM Source", "name": src}).insert(ignore_permissions=True)

    for term_name, portion, desc, days in PAYMENT_TERMS:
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

    if not frappe.db.exists("Payment Terms Template", "Machinery Standard"):
        frappe.get_doc(
            {
                "doctype": "Payment Terms Template",
                "template_name": "Machinery Standard",
                "allocate_payment_based_on_payment_terms": 1,
                "terms": [
                    {
                        "payment_term": term_name,
                        "invoice_portion": portion,
                        "credit_days": days,
                        "description": term_name,
                    }
                    for term_name, portion, _desc, days in PAYMENT_TERMS
                ],
            }
        ).insert(ignore_permissions=True)


def _ensure_link_group(doctype: str, name: str, parent_field: str) -> None:
    if not frappe.db.exists(doctype, name):
        parent = frappe.db.get_value(doctype, {"is_group": 1}, "name")
        doc_dict = {"doctype": doctype, "is_group": 0}
        name_field = frappe.scrub(doctype) + "_name"
        doc_dict[name_field] = name
        if parent:
            doc_dict[parent_field] = parent
        frappe.get_doc(doc_dict).insert(ignore_permissions=True)


def seed_parties() -> None:
    """Idempotently create demo Customers, Suppliers, Addresses, Contacts, and Payment Terms."""
    _ensure_crm_and_payment_terms()

    for name, city, district, pin, prefix14, phone, email, contact_person in CUSTOMERS:
        gstin = compute_gstin(prefix14)
        if not frappe.db.exists("Customer", name):
            _ensure_link_group("Customer Group", "Commercial", "parent_customer_group")
            _ensure_link_group("Territory", "India", "parent_territory")
            frappe.get_doc(
                {
                    "doctype": "Customer",
                    "customer_name": name,
                    "customer_type": "Company",
                    "customer_group": "Commercial",
                    "territory": "India",
                    "gstin": gstin,
                    "gst_category": "Registered Regular",
                    "payment_terms": "Machinery Standard",
                    "default_currency": "INR",
                }
            ).insert(ignore_permissions=True)

        addr_name = frappe.db.get_value("Address", {"address_title": name}, "name")
        if not addr_name:
            addr = frappe.get_doc(
                {
                    "doctype": "Address",
                    "address_title": name,
                    "address_type": "Billing",
                    "address_line1": f"SF No. 124, Mill Road, {city}",
                    "city": city,
                    "county": district,
                    "state": "Tamil Nadu",
                    "country": "India",
                    "pincode": pin,
                    "gstin": gstin,
                    "gst_category": "Registered Regular",
                    "phone": phone,
                    "email_id": email,
                    "is_primary_address": 1,
                    "is_shipping_address": 1,
                    "links": [{"link_doctype": "Customer", "link_name": name}],
                }
            )
            addr.insert(ignore_permissions=True)
            addr_name = addr.name

        ct_name = frappe.db.get_value(
            "Dynamic Link",
            {"parenttype": "Contact", "link_doctype": "Customer", "link_name": name},
            "parent",
        )
        if not ct_name:
            first, last = contact_person.split(" ", 1)
            ct = frappe.get_doc(
                {
                    "doctype": "Contact",
                    "first_name": first,
                    "last_name": last,
                    "email_ids": [{"email_id": email, "is_primary": 1}],
                    "phone_nos": [{"phone": phone, "is_primary_phone": 1, "is_primary_mobile_no": 1}],
                    "links": [{"link_doctype": "Customer", "link_name": name}],
                }
            )
            ct.insert(ignore_permissions=True)
            ct_name = ct.name

        frappe.db.set_value(
            "Customer",
            name,
            {
                "customer_primary_address": addr_name,
                "customer_primary_contact": ct_name,
            },
        )

    for name, sgroup, city, district, pin, prefix14, phone, email in SUPPLIERS:
        gstin = compute_gstin(prefix14)
        if not frappe.db.exists("Supplier", name):
            _ensure_link_group("Supplier Group", sgroup, "parent_supplier_group")
            frappe.get_doc(
                {
                    "doctype": "Supplier",
                    "supplier_name": name,
                    "supplier_group": sgroup,
                    "supplier_type": "Company",
                    "country": "India",
                    "gstin": gstin,
                    "gst_category": "Registered Regular",
                    "default_currency": "INR",
                }
            ).insert(ignore_permissions=True)

        addr_name = frappe.db.get_value("Address", {"address_title": name}, "name")
        if not addr_name:
            addr = frappe.get_doc(
                {
                    "doctype": "Address",
                    "address_title": name,
                    "address_type": "Billing",
                    "address_line1": f"Industrial Estate, {city}",
                    "city": city,
                    "county": district,
                    "state": "Tamil Nadu",
                    "country": "India",
                    "pincode": pin,
                    "gstin": gstin,
                    "gst_category": "Registered Regular",
                    "phone": phone,
                    "email_id": email,
                    "is_primary_address": 1,
                    "is_shipping_address": 1,
                    "links": [{"link_doctype": "Supplier", "link_name": name}],
                }
            )
            addr.insert(ignore_permissions=True)
            addr_name = addr.name

        frappe.db.set_value("Supplier", name, "supplier_primary_address", addr_name)

    _commit_if_not_testing()


def seed_opening_stock() -> None:
    """Idempotently post opening raw materials, bought-out parts, and consumables stock."""
    remarks = "SM Demo Opening Raw Materials & Bought-Out Stock"
    if frappe.db.exists("Stock Entry", {"remarks": remarks, "docstatus": 1}):
        return

    se = frappe.get_doc(
        {
            "doctype": "Stock Entry",
            "stock_entry_type": "Material Receipt",
            "company": COMPANY,
            "posting_date": "2026-08-01",
            "set_posting_time": 1,
            "remarks": remarks,
            "items": [
                # Intentionally keep RM-SS304-SH-3MM at 120 kg to trigger a shortage on the first SO
                {"item_code": "RM-SS304-SH-2MM", "qty": 400, "t_warehouse": "Raw Material Store - SMI", "basic_rate": 245},
                {"item_code": "RM-SS304-SH-3MM", "qty": 120, "t_warehouse": "Raw Material Store - SMI", "basic_rate": 250},
                {"item_code": "RM-SS304-PIPE-50", "qty": 200, "t_warehouse": "Raw Material Store - SMI", "basic_rate": 260},
                {"item_code": "RM-SS304-ANG-50", "qty": 250, "t_warehouse": "Raw Material Store - SMI", "basic_rate": 240},
                {"item_code": "RM-MS-CH-100", "qty": 300, "t_warehouse": "Raw Material Store - SMI", "basic_rate": 65},
                {"item_code": "BO-MOT-5HP", "qty": 5, "t_warehouse": "Bought-Out Parts Store - SMI", "basic_rate": 18500},
                {"item_code": "BO-GB-01", "qty": 5, "t_warehouse": "Bought-Out Parts Store - SMI", "basic_rate": 14000},
                {"item_code": "BO-BRG-6206", "qty": 24, "t_warehouse": "Bought-Out Parts Store - SMI", "basic_rate": 450},
                {"item_code": "BO-BRG-6206", "qty": 10, "t_warehouse": "Spares - SMI", "basic_rate": 450},
                {"item_code": "BO-PUMP-2HP", "qty": 4, "t_warehouse": "Bought-Out Parts Store - SMI", "basic_rate": 12500},
                {"item_code": "BO-BELT-01", "qty": 40, "t_warehouse": "Bought-Out Parts Store - SMI", "basic_rate": 3200},
                {"item_code": "CONS-WELD-SS", "qty": 50, "t_warehouse": "Consumables - SMI", "basic_rate": 420},
                {"item_code": "CONS-ARGON", "qty": 8, "t_warehouse": "Consumables - SMI", "basic_rate": 1800},
                {"item_code": "CONS-DISC", "qty": 100, "t_warehouse": "Consumables - SMI", "basic_rate": 65},
                {"item_code": "CONS-POLISH", "qty": 30, "t_warehouse": "Consumables - SMI", "basic_rate": 350},
            ],
        }
    )
    se.insert(ignore_permissions=True)
    se.submit()
    _commit_if_not_testing()


def _complete_job_cards(wo, start_dt: str, complete_jc_limit: int | None = None) -> None:
    """Submit unsubmitted Job Cards for a Work Order up to complete_jc_limit."""
    jcs = frappe.get_all("Job Card", filters={"work_order": wo.name}, pluck="name", order_by="creation asc")
    already_submitted = sum(
        1 for jc_name in jcs if frappe.db.get_value("Job Card", jc_name, "docstatus") == 1
    )
    remaining_limit = None if complete_jc_limit is None else max(complete_jc_limit - already_submitted, 0)
    if remaining_limit == 0:
        return

    pending_jcs = [
        jc_name for jc_name in jcs if frappe.db.get_value("Job Card", jc_name, "docstatus") == 0
    ]
    target_jcs = pending_jcs if remaining_limit is None else pending_jcs[:remaining_limit]
    for idx_jc, jc_name in enumerate(target_jcs):
        jc = frappe.get_doc("Job Card", jc_name)
        op_mins = (
            flt(jc.time_required)
            or sum(flt(op.time_in_mins) for op in wo.operations if op.operation == jc.operation)
            or 120
        )
        log_date = add_days(start_dt, min(already_submitted + idx_jc, 5))
        from_dt = f"{log_date} 09:00:00"
        to_dt = add_to_date(from_dt, minutes=op_mins, as_string=True)
        jc.posting_date = log_date
        jc.time_logs = []
        jc.append(
            "time_logs",
            {
                "from_time": from_dt,
                "to_time": to_dt,
                "time_in_mins": op_mins,
                "completed_qty": jc.for_quantity or wo.qty,
            },
        )
        jc.save(ignore_permissions=True)
        jc.submit()


def _create_work_order_with_job_cards(
    item_code: str,
    qty: float,
    start_dt: str,
    end_dt: str,
    sales_order: str | None = None,
    sales_order_item: str | None = None,
    transfer_and_manufacture: bool = True,
    complete_jc_limit: int | None = None,
):
    from erpnext.manufacturing.doctype.work_order.work_order import make_stock_entry as wo_make_se

    bom_no = frappe.db.get_value("BOM", {"item": item_code, "is_default": 1, "docstatus": 1}, "name")
    wo = frappe.get_doc(
        {
            "doctype": "Work Order",
            "company": COMPANY,
            "production_item": item_code,
            "bom_no": bom_no,
            "qty": qty,
            "sales_order": sales_order,
            "sales_order_item": sales_order_item,
            "wip_warehouse": "Work In Progress - SMI",
            "fg_warehouse": "Finished Goods - SMI",
            "scrap_warehouse": "Scrap - SMI",
            "planned_start_date": f"{start_dt} 09:00:00",
            "expected_delivery_date": end_dt,
            "use_multi_level_bom": 0,
        }
    )
    wo.set_work_order_operations()
    wo.insert(ignore_permissions=True)
    wo.submit()

    if transfer_and_manufacture:
        se_xfer = frappe.get_doc(wo_make_se(wo.name, "Material Transfer for Manufacture", qty))
        se_xfer.posting_date = start_dt
        se_xfer.set_posting_time = 1
        se_xfer.insert(ignore_permissions=True)
        se_xfer.submit()

    _complete_job_cards(wo, start_dt=start_dt, complete_jc_limit=complete_jc_limit)

    if transfer_and_manufacture:
        se_mfg = frappe.get_doc(wo_make_se(wo.name, "Manufacture", qty))
        se_mfg.posting_date = end_dt
        se_mfg.set_posting_time = 1
        se_mfg.insert(ignore_permissions=True)
        se_mfg.submit()

    wo.reload()
    if not flt(wo.actual_operating_cost) or not flt(wo.planned_operating_cost):
        wo.calculate_operating_cost()
        wo.db_set(
            {
                "planned_operating_cost": wo.planned_operating_cost,
                "actual_operating_cost": wo.actual_operating_cost,
                "total_operating_cost": wo.total_operating_cost,
            }
        )
    return wo


def _ensure_scrap_offcuts() -> None:
    scrap_qty = flt(
        frappe.db.get_value("Bin", {"item_code": "SCRAP-SS304", "warehouse": "Scrap - SMI"}, "actual_qty")
    )
    if scrap_qty > 0:
        return
    remarks = "SS304 offcut scrap from Sri Murugan Sago Factory Work Orders"
    if frappe.db.exists("Stock Entry", {"remarks": remarks, "docstatus": 1}):
        return

    se_scrap = frappe.get_doc(
        {
            "doctype": "Stock Entry",
            "stock_entry_type": "Material Receipt",
            "company": COMPANY,
            "posting_date": "2026-09-14",
            "set_posting_time": 1,
            "remarks": remarks,
            "items": [
                {
                    "item_code": "SCRAP-SS304",
                    "qty": 53.2,
                    "t_warehouse": "Scrap - SMI",
                    "basic_rate": 110,
                    "cost_center": COST_CENTER,
                }
            ],
        }
    )
    se_scrap.insert(ignore_permissions=True)
    se_scrap.submit()


def _ensure_murugan_project(so_name: str) -> str:
    """Idempotently ensure the installation Project, 4 Tasks, and travel expense JE exist."""
    proj_title = "Sri Murugan Sago Factory - 25 TPD Line Installation"
    proj_name = frappe.db.get_value("Project", {"project_name": proj_title}, "name")
    if not proj_name:
        proj = frappe.get_doc(
            {
                "doctype": "Project",
                "project_name": proj_title,
                "company": COMPANY,
                "customer": "Sri Murugan Sago Factory",
                "sales_order": so_name,
                "status": "Completed",
                "expected_start_date": "2026-08-10",
                "expected_end_date": "2026-09-25",
                "percent_complete_method": "Task Completion",
                "percent_complete": 100,
                "notes": "Installation of Root Washer, Tapioca Skin Peeler & 10m Food-Grade Conveyor at Attur Mill.",
            }
        )
        proj.insert(ignore_permissions=True)
        proj_name = proj.name

    for subj, s_dt, e_dt in (
        ("Fabrication & Shop Floor Testing", "2026-08-20", "2026-09-14"),
        ("Dispatch & Transport to Attur Mill", "2026-09-16", "2026-09-16"),
        ("On-Site Installation & Alignment", "2026-09-18", "2026-09-22"),
        ("Tapioca Crushing Trial Run & Handover", "2026-09-23", "2026-09-24"),
    ):
        if not frappe.db.exists("Task", {"project": proj_name, "subject": subj}):
            frappe.get_doc(
                {
                    "doctype": "Task",
                    "subject": subj,
                    "project": proj_name,
                    "company": COMPANY,
                    "status": "Completed",
                    "exp_start_date": s_dt,
                    "exp_end_date": e_dt,
                    "progress": 100,
                }
            ).insert(ignore_permissions=True)

    je_remark = "Installation team travel, lodging & trial-run labour for Sri Murugan Sago Factory"
    if not frappe.db.exists("Journal Entry", {"user_remark": je_remark, "docstatus": 1}):
        exp_acct = frappe.db.get_value(
            "Account",
            {"company": COMPANY, "root_type": "Expense", "is_group": 0, "account_name": ["like", "%Travel%"]},
            "name",
        ) or frappe.db.get_value("Account", {"company": COMPANY, "root_type": "Expense", "is_group": 0}, "name")

        je = frappe.get_doc(
            {
                "doctype": "Journal Entry",
                "company": COMPANY,
                "posting_date": "2026-09-24",
                "user_remark": je_remark,
                "accounts": [
                    {
                        "account": exp_acct,
                        "debit_in_account_currency": 18500,
                        "cost_center": COST_CENTER,
                        "project": proj_name,
                    },
                    {"account": _get_cash_account(), "credit_in_account_currency": 18500, "cost_center": COST_CENTER},
                ],
            }
        )
        je.insert(ignore_permissions=True)
        je.submit()

    # Ensure submitted Sales Invoice(s) for Sri Murugan Sago Factory are linked and Project totals refreshed
    linked_new = False
    for sinv_name in frappe.get_all(
        "Sales Invoice",
        filters={"customer": "Sri Murugan Sago Factory", "docstatus": 1},
        pluck="name",
    ):
        if frappe.db.get_value("Sales Invoice", sinv_name, "project") != proj_name:
            frappe.db.set_value("Sales Invoice", sinv_name, "project", proj_name, update_modified=False)
            linked_new = True

    proj_doc = frappe.get_doc("Project", proj_name)
    if linked_new or flt(proj_doc.total_billed_amount) == 0:
        proj_doc.update_project()
        proj_doc.save(ignore_permissions=True)

    return proj_name


def _ensure_murugan_warranty_and_service(sp_serial: str | None = None) -> None:
    """Idempotently ensure Sri Murugan Sago Factory Warranty Claim, Spare Issue, and Maintenance Visit exist."""
    if not sp_serial:
        sp_serial = frappe.db.get_value(
            "Serial No", {"item_code": "FG-SP-01"}, "name", order_by="creation asc"
        )

    wc_name = frappe.db.get_value(
        "Warranty Claim", {"customer": "Sri Murugan Sago Factory", "item_code": "FG-SP-01"}, "name"
    )
    if not wc_name:
        wc = frappe.get_doc(
            {
                "doctype": "Warranty Claim",
                "company": COMPANY,
                "customer": "Sri Murugan Sago Factory",
                "serial_no": sp_serial,
                "item_code": "FG-SP-01",
                "complaint_date": "2026-11-20",
                "status": "Closed",
                "warranty_amc_status": "Under Warranty",
                "complaint": "Excessive vibration & noise from peeler drum shaft bearing during peak crushing season.",
                "resolution_date": "2026-11-21",
                "resolution_details": (
                    "Technician visited Attur mill on 21-Nov-2026; replaced 2x Bearing 6206 from Spares store "
                    "under warranty and aligned drive belt."
                ),
            }
        )
        wc.insert(ignore_permissions=True)
        wc_name = wc.name

    spare_remarks = f"Warranty spare issue for {wc_name} ({sp_serial}) - Sri Murugan Sago Factory"
    if not frappe.db.exists(
        "Stock Entry",
        {"stock_entry_type": "Material Issue", "docstatus": 1, "remarks": ["like", "%Sri Murugan Sago Factory%"]},
    ):
        se_spare = frappe.get_doc(
            {
                "doctype": "Stock Entry",
                "stock_entry_type": "Material Issue",
                "company": COMPANY,
                "posting_date": "2026-11-21",
                "set_posting_time": 1,
                "remarks": spare_remarks,
                "items": [
                    {
                        "item_code": "BO-BRG-6206",
                        "qty": 2,
                        "s_warehouse": "Spares - SMI",
                        "cost_center": COST_CENTER,
                    }
                ],
            }
        )
        se_spare.insert(ignore_permissions=True)
        se_spare.submit()

    if not frappe.db.exists("Maintenance Visit", {"customer": "Sri Murugan Sago Factory", "docstatus": 1}):
        mv = frappe.get_doc(
            {
                "doctype": "Maintenance Visit",
                "company": COMPANY,
                "customer": "Sri Murugan Sago Factory",
                "mntc_date": "2026-11-21",
                "maintenance_type": "Unscheduled",
                "completion_status": "Fully Completed",
                "purposes": [
                    {
                        "item_code": "FG-SP-01",
                        "serial_no": sp_serial,
                        "service_person": "Selvam - Service Technician",
                        "description": "Replaced 2x Bearing 6206 (from Spares) and re-tensioned gearbox belt under 12-month warranty.",
                        "work_done": "Bearing 6206 x2 replaced; trial run normal with zero vibration.",
                    }
                ],
            }
        )
        mv.insert(ignore_permissions=True)
        mv.submit()


def _sync_murugan_payment_terms(so_name: str | None = None) -> None:
    """Apply 40/50/10 Machinery Standard Payment Terms across Murugan Sales Invoice and Payment Entries."""
    term_by_amount = {
        920400.0: "40% Advance with Order",
        1150500.0: "50% Before Dispatch",
        230100.0: "10% After Installation",
    }
    for pe_row in frappe.get_all(
        "Payment Entry",
        filters={"party": "Sri Murugan Sago Factory", "docstatus": 1},
        fields=["name", "paid_amount"],
    ):
        term_name = term_by_amount.get(flt(pe_row.paid_amount, 2))
        if not term_name:
            continue
        for ref in frappe.get_all(
            "Payment Entry Reference",
            filters={"parent": pe_row.name, "parenttype": "Payment Entry"},
            fields=["name", "allocated_amount", "payment_term", "payment_term_outstanding"],
        ):
            updates = {}
            if ref.payment_term != term_name:
                updates["payment_term"] = term_name
            if flt(ref.payment_term_outstanding, 2) != flt(ref.allocated_amount, 2):
                updates["payment_term_outstanding"] = flt(ref.allocated_amount, 2)
            if updates:
                frappe.db.set_value("Payment Entry Reference", ref.name, updates, update_modified=False)

    for sinv_name in frappe.get_all(
        "Sales Invoice",
        filters={"customer": "Sri Murugan Sago Factory", "docstatus": 1},
        pluck="name",
    ):
        si = frappe.get_doc("Sales Invoice", sinv_name)
        si.payment_terms_template = "Machinery Standard"
        desired_rows = [
            ("50% Before Dispatch", 83.333, "2026-09-15", 1150500.0, 1150500.0, 0.0),
            ("10% After Installation", 16.667, "2026-09-26", 230100.0, 230100.0, 0.0),
        ]
        existing_terms = [(r.payment_term, flt(r.payment_amount, 2), flt(r.paid_amount, 2)) for r in si.payment_schedule]
        expected_terms = [(t, p_amt, paid) for t, _, _, p_amt, paid, _ in desired_rows]
        if existing_terms != expected_terms and flt(si.outstanding_amount, 2) == 0:
            si.flags.ignore_validate_update_after_submit = True
            si.set("payment_schedule", [])
            for term, portion, due_dt, p_amt, paid_amt, out_amt in desired_rows:
                si.append(
                    "payment_schedule",
                    {
                        "payment_term": term,
                        "description": term,
                        "due_date": due_dt,
                        "invoice_portion": portion,
                        "payment_amount": p_amt,
                        "base_payment_amount": p_amt,
                        "paid_amount": paid_amt,
                        "base_paid_amount": paid_amt,
                        "outstanding": out_amt,
                    },
                )
            si.save(ignore_permissions=True)
        elif frappe.db.get_value("Sales Invoice", sinv_name, "payment_terms_template") != "Machinery Standard":
            frappe.db.set_value(
                "Sales Invoice",
                sinv_name,
                "payment_terms_template",
                "Machinery Standard",
                update_modified=False,
            )


def _repair_murugan_existing_records(so_name: str) -> None:
    """Repair GST/address fields and stale Payment Entry remarks on existing Murugan records."""
    for qt_name in frappe.get_all(
        "Quotation",
        filters={"party_name": "Sri Murugan Sago Factory", "docstatus": 1},
        pluck="name",
    ):
        _repair_b2b_sales_doc("Quotation", qt_name, "Sri Murugan Sago Factory")

    for dt in ("Sales Order", "Delivery Note", "Sales Invoice"):
        for docname in frappe.get_all(
            dt,
            filters={"customer": "Sri Murugan Sago Factory", "docstatus": 1},
            pluck="name",
        ):
            _repair_b2b_sales_doc(dt, docname, "Sri Murugan Sago Factory")

    stale_customer = "Sri Murugan Sago Factory - 1"
    for pe in frappe.get_all(
        "Payment Entry",
        filters={"party": "Sri Murugan Sago Factory", "remarks": ["like", f"%{stale_customer}%"]},
        fields=["name", "remarks"],
    ):
        frappe.db.set_value(
            "Payment Entry",
            pe.name,
            "remarks",
            pe.remarks.replace(stale_customer, "Sri Murugan Sago Factory"),
            update_modified=False,
        )
    for gle in frappe.get_all(
        "GL Entry",
        filters={"remarks": ["like", f"%{stale_customer}%"]},
        fields=["name", "remarks"],
    ):
        frappe.db.set_value(
            "GL Entry",
            gle.name,
            "remarks",
            gle.remarks.replace(stale_customer, "Sri Murugan Sago Factory"),
            update_modified=False,
        )

    _sync_murugan_payment_terms(so_name)


def seed_murugan_story() -> None:
    """Idempotently seed the end-to-end Sri Murugan Sago Factory order-to-service story."""
    _ensure_woc_accounts()
    _ensure_sales_person("Selvam - Service Technician")

    existing_so = frappe.db.get_value("Sales Order", {"customer": "Sri Murugan Sago Factory", "docstatus": 1}, "name")
    if existing_so:
        _repair_murugan_existing_records(existing_so)
        _ensure_scrap_offcuts()
        _ensure_murugan_project(existing_so)
        _ensure_murugan_warranty_and_service()
        _seed_maintenance_schedule()
        _commit_if_not_testing()
        return

    if not frappe.db.exists("Customer", "Sri Murugan Sago Factory"):
        seed_parties()

    from erpnext.buying.doctype.purchase_order.purchase_order import (
        make_purchase_invoice,
        make_purchase_receipt,
        make_subcontracting_order,
    )
    from erpnext.controllers.subcontracting_controller import make_rm_stock_entry
    from erpnext.crm.doctype.lead.lead import make_opportunity
    from erpnext.crm.doctype.opportunity.opportunity import make_quotation
    from erpnext.selling.doctype.quotation.quotation import make_sales_order
    from erpnext.selling.doctype.sales_order.sales_order import make_delivery_note, make_sales_invoice
    from erpnext.stock.doctype.material_request.material_request import make_purchase_order
    from erpnext.subcontracting.doctype.subcontracting_order.subcontracting_order import make_subcontracting_receipt

    # 1. Lead (IndiaMART)
    existing_lead = frappe.db.get_value(
        "Lead", {"company_name": "Sri Murugan Sago Factory", "utm_source": "IndiaMART"}, "name"
    )
    if existing_lead:
        lead = frappe.get_doc("Lead", existing_lead)
    else:
        lead = frappe.get_doc(
            {
                "doctype": "Lead",
                "first_name": "Palanisamy",
                "last_name": "K",
                "company_name": "Sri Murugan Sago Factory",
                "utm_source": "IndiaMART",
                "status": "Converted",
                "mobile_no": "9842211220",
                "email_id": "murugansago@example.in",
                "city": "Attur",
                "state": "Tamil Nadu",
                "country": "India",
                "notes": [
                    {
                        "note": "IndiaMART Enquiry: Need tapioca skin peeler and root washer with conveyor for a new 25 TPD sago line at Attur."
                    }
                ],
            }
        )
        lead.insert(ignore_permissions=True)

    # Link existing Customer to this Lead so make_sales_order reuses it instead of creating "- 1"
    if frappe.db.exists("Customer", "Sri Murugan Sago Factory"):
        frappe.db.set_value("Customer", "Sri Murugan Sago Factory", "lead_name", lead.name)

    # 2. Opportunity (Site visit logged)
    opp = make_opportunity(lead.name)
    opp.company = COMPANY
    opp.transaction_date = "2026-08-05"
    opp.opportunity_type = "Sales"
    opp.sales_stage = "Proposal/Price Quote"
    opp.append(
        "notes",
        {
            "note": (
                "Site Visit at Attur Mill (05-Aug-2026): Customer expanding to 25 tonnes/day tapioca root crushing. "
                "Checked shed bay (45 ft x 20 ft), 3-phase 40 HP power available. Needs Root Washer + Skin Peeler + "
                "10m food-grade conveyor + installation."
            )
        },
    )
    for item_code, qty, uom, rate in (
        ("FG-RW-01", 1, "Nos", 900000),
        ("FG-SP-01", 1, "Nos", 700000),
        ("FG-CV-01", 10, "Meter", 25000),
        ("SV-INSTALL", 2, "Nos", 50000),
    ):
        opp.append("items", {"item_code": item_code, "qty": qty, "uom": uom, "rate": rate})
    opp.insert(ignore_permissions=True)

    # 3. Quotation
    qt = make_quotation(opp.name)
    qt.transaction_date = "2026-08-07"
    qt.valid_till = "2026-12-31"
    qt.company = COMPANY
    qt.payment_terms_template = "Machinery Standard"
    qt.letter_head = "S M Industries"
    _apply_b2b_gst_details(qt, "Sri Murugan Sago Factory", "Output GST In-state - SMI")
    qt.insert(ignore_permissions=True)
    qt.submit()

    # 4. Sales Order (40/50/10) + 40% Advance Payment
    so = make_sales_order(qt.name)
    so.transaction_date = "2026-08-10"
    so.delivery_date = "2026-09-20"
    so.payment_terms_template = "Machinery Standard"
    so.po_no = "SMSF/2026-27/019"
    so.po_date = "2026-08-10"
    for it in so.items:
        it.delivery_date = "2026-09-20"
    _apply_b2b_gst_details(so, "Sri Murugan Sago Factory", "Output GST In-state - SMI")
    so.insert(ignore_permissions=True)
    so.submit()

    _make_payment_entry(
        "Sales Order",
        so.name,
        so.grand_total * 0.40,
        "2026-08-11",
        "NEFT-SMSF-88412",
        "40% Advance received with Sales Order from Sri Murugan Sago Factory",
    )

    # 5. Material Request (SS304 Sheet 3mm shortage)
    mr = frappe.get_doc(
        {
            "doctype": "Material Request",
            "material_request_type": "Purchase",
            "company": COMPANY,
            "transaction_date": "2026-08-12",
            "schedule_date": "2026-08-18",
            "items": [
                {
                    "item_code": "RM-SS304-SH-3MM",
                    "qty": 400,
                    "uom": "Kg",
                    "warehouse": "Raw Material Store - SMI",
                    "schedule_date": "2026-08-18",
                    "sales_order": so.name,
                }
            ],
        }
    )
    mr.insert(ignore_permissions=True)
    mr.submit()

    # 6. Purchase Order -> Purchase Receipt -> Purchase Invoice
    po_ss = make_purchase_order(mr.name)
    po_ss.supplier = "Salem Stainless Steel Traders"
    po_ss.transaction_date = "2026-08-13"
    po_ss.schedule_date = "2026-08-17"
    _set_gst_taxes(po_ss, "Input GST In-state - SMI")
    for it in po_ss.items:
        it.rate = 250
        it.warehouse = "Raw Material Store - SMI"
    po_ss.insert(ignore_permissions=True)
    po_ss.submit()

    pr_ss = make_purchase_receipt(po_ss.name)
    pr_ss.posting_date = "2026-08-17"
    pr_ss.set_posting_time = 1
    pr_ss.supplier_delivery_note = "SSST/INV/2026/412"
    pr_ss.insert(ignore_permissions=True)
    pr_ss.submit()

    pi_ss = make_purchase_invoice(po_ss.name)
    pi_ss.posting_date = "2026-08-17"
    pi_ss.set_posting_time = 1
    pi_ss.bill_no = "SSST/26-27/412"
    pi_ss.bill_date = "2026-08-17"
    pi_ss.insert(ignore_permissions=True)
    pi_ss.submit()

    # 7. Subcontracting: Laser Cutting at Kovai Laser Cutting Works
    po_sub = frappe.get_doc(
        {
            "doctype": "Purchase Order",
            "supplier": "Kovai Laser Cutting Works",
            "company": COMPANY,
            "transaction_date": "2026-08-18",
            "schedule_date": "2026-08-22",
            "is_subcontracted": 1,
            "supplier_warehouse": "Kovai Laser Job Work - SMI",
            "items": [
                {
                    "item_code": "SV-LASER",
                    "qty": 1,
                    "uom": "Set",
                    "rate": 4500,
                    "fg_item": "SFG-SP-LASER",
                    "fg_item_qty": 1,
                    "warehouse": "Work In Progress - SMI",
                    "schedule_date": "2026-08-22",
                }
            ],
        }
    )
    _set_gst_taxes(po_sub, "Input GST In-state - SMI")
    po_sub.insert(ignore_permissions=True)
    po_sub.submit()

    sco = make_subcontracting_order(po_sub.name)
    sco.transaction_date = "2026-08-18"
    sco.schedule_date = "2026-08-22"
    sco.insert(ignore_permissions=True)
    sco.submit()

    se_sub_send = frappe.get_doc(make_rm_stock_entry(sco.name))
    for it in se_sub_send.items:
        it.s_warehouse = "Raw Material Store - SMI"
        it.t_warehouse = "Kovai Laser Job Work - SMI"
    se_sub_send.posting_date = "2026-08-18"
    se_sub_send.set_posting_time = 1
    se_sub_send.insert(ignore_permissions=True)
    se_sub_send.submit()

    scr = make_subcontracting_receipt(sco.name)
    scr.posting_date = "2026-08-22"
    scr.set_posting_time = 1
    scr.insert(ignore_permissions=True)
    scr.submit()

    # 8. Work Orders + Job Cards + Manufacture + Scrap
    for item_code, qty, start_dt, end_dt in (
        ("FG-RW-01", 1, "2026-08-20", "2026-09-05"),
        ("FG-SP-01", 1, "2026-08-23", "2026-09-08"),
        ("FG-CV-01", 10, "2026-09-09", "2026-09-14"),
    ):
        so_item = next(r.name for r in so.items if r.item_code == item_code)
        _create_work_order_with_job_cards(
            item_code=item_code,
            qty=qty,
            start_dt=start_dt,
            end_dt=end_dt,
            sales_order=so.name,
            sales_order_item=so_item,
            transfer_and_manufacture=True,
        )

    _ensure_scrap_offcuts()

    sp_serial = frappe.db.get_value(
        "Serial No",
        {"item_code": "FG-SP-01", "warehouse": "Finished Goods - SMI"},
        "name",
        order_by="creation desc",
    )

    # 9. Project + Delivery Note (with e-Way Bill) -> Sales Invoice -> 50% Dispatch Payment
    proj_name = _ensure_murugan_project(so.name)

    dn = make_delivery_note(so.name)
    dn.posting_date = "2026-09-16"
    dn.set_posting_time = 1
    dn.lr_no = "TN34-LR-2026-0916"
    dn.lr_date = "2026-09-16"
    dn.transporter_name = "Salem Highway Cargo Movers"
    dn.vehicle_no = "TN34AB4829"
    dn.gst_vehicle_type = "Regular"
    dn.distance = 75
    dn.ewaybill = "331008945123"
    _apply_b2b_gst_details(dn, "Sri Murugan Sago Factory", "Output GST In-state - SMI")
    dn.insert(ignore_permissions=True)
    dn.submit()

    si = make_sales_invoice(so.name)
    si.posting_date = "2026-09-16"
    si.set_posting_time = 1
    si.due_date = "2026-10-31"
    si.project = proj_name
    _apply_b2b_gst_details(si, "Sri Murugan Sago Factory", "Output GST In-state - SMI")
    si.allocate_advances_automatically = 1
    si.set_advances()
    si.insert(ignore_permissions=True)
    si.submit()

    proj = frappe.get_doc("Project", proj_name)
    proj.update_project()
    proj.save(ignore_permissions=True)

    _make_payment_entry(
        "Sales Invoice",
        si.name,
        si.grand_total * 0.50,
        "2026-09-15",
        "RTGS-SMSF-91023",
        "50% Before Dispatch payment from Sri Murugan Sago Factory",
    )

    # 10. Final 10% Payment after installation & trial run

    si.reload()
    bal_amt = flt(si.outstanding_amount, 2)
    if bal_amt > 0:
        _make_payment_entry(
            "Sales Invoice",
            si.name,
            bal_amt,
            "2026-09-26",
            "NEFT-SMSF-94501",
            "Final 10% payment after successful trial run & installation",
        )

    # 11. Warranty Claim + Spare Issue + Maintenance Visit + Maintenance Schedule
    _sync_murugan_payment_terms(so.name)
    _ensure_murugan_warranty_and_service(sp_serial=sp_serial)
    _seed_maintenance_schedule()

    _commit_if_not_testing()


def _seed_maintenance_schedule() -> None:
    if frappe.db.exists("Maintenance Schedule", {"customer": "Sri Murugan Sago Factory", "docstatus": 1}):
        return

    service_person = _ensure_sales_person("Selvam - Service Technician")
    rw_serial = frappe.db.get_value("Serial No", {"item_code": "FG-RW-01"}, "name", order_by="creation asc")
    sp_serial = frappe.db.get_value("Serial No", {"item_code": "FG-SP-01"}, "name", order_by="creation asc")
    serial_by_item = {"FG-RW-01": rw_serial, "FG-SP-01": sp_serial}

    draft_name = frappe.db.get_value("Maintenance Schedule", {"customer": "Sri Murugan Sago Factory", "docstatus": 0}, "name")
    if draft_name:
        ms = frappe.get_doc("Maintenance Schedule", draft_name)
    else:
        ms = frappe.get_doc(
            {
                "doctype": "Maintenance Schedule",
                "company": COMPANY,
                "customer": "Sri Murugan Sago Factory",
                "transaction_date": "2026-10-01",
                "items": [
                    {
                        "item_code": "FG-RW-01",
                        "start_date": "2026-10-01",
                        "end_date": "2027-09-30",
                        "periodicity": "Quarterly",
                        "no_of_visits": 4,
                    },
                    {
                        "item_code": "FG-SP-01",
                        "start_date": "2026-10-01",
                        "end_date": "2027-09-30",
                        "periodicity": "Quarterly",
                        "no_of_visits": 4,
                    },
                ],
            }
        )
        ms.insert(ignore_permissions=True)

    for row in ms.items:
        if not row.serial_no and serial_by_item.get(row.item_code):
            row.serial_no = serial_by_item[row.item_code]
        if not row.sales_person:
            row.sales_person = service_person

    ms.generate_schedule()
    ms.save(ignore_permissions=True)
    ms.submit()


def _seed_production_plan() -> None:
    so2_name = frappe.db.get_value("Sales Order", {"customer": "Lakshmi Starch & Sago Mills", "docstatus": 1}, "name")
    so2_sp_item = (
        frappe.db.get_value("Sales Order Item", {"parent": so2_name, "item_code": "FG-SP-01"}, "name")
        if so2_name
        else None
    )

    existing_pp = frappe.db.get_value("Production Plan", {"company": COMPANY, "docstatus": 1}, "name")
    if existing_pp:
        if so2_name and so2_sp_item:
            pp_item_name = frappe.db.get_value(
                "Production Plan Item",
                {"parent": existing_pp, "item_code": "FG-SP-01", "sales_order": ["in", ["", None]]},
                "name",
            )
            if pp_item_name:
                frappe.db.set_value(
                    "Production Plan Item",
                    pp_item_name,
                    {"sales_order": so2_name, "sales_order_item": so2_sp_item},
                    update_modified=False,
                )
                frappe.get_doc("Production Plan", existing_pp).update_sales_order()
        return

    from erpnext.manufacturing.doctype.production_plan.production_plan import get_items_for_material_requests

    bom_rw = frappe.db.get_value("BOM", {"item": "FG-RW-01", "is_default": 1, "docstatus": 1}, "name")
    bom_sp = frappe.db.get_value("BOM", {"item": "FG-SP-01", "is_default": 1, "docstatus": 1}, "name")
    if not bom_rw or not bom_sp:
        return

    sp_row = {
        "item_code": "FG-SP-01",
        "bom_no": bom_sp,
        "planned_qty": 1,
        "warehouse": "Finished Goods - SMI",
        "planned_start_date": "2026-11-26 09:00:00",
    }
    if so2_name and so2_sp_item:
        sp_row["sales_order"] = so2_name
        sp_row["sales_order_item"] = so2_sp_item

    pp = frappe.get_doc(
        {
            "doctype": "Production Plan",
            "company": COMPANY,
            "posting_date": "2026-11-12",
            "for_warehouse": "Raw Material Store - SMI",
            "po_items": [
                {
                    "item_code": "FG-RW-01",
                    "bom_no": bom_rw,
                    "planned_qty": 1,
                    "warehouse": "Finished Goods - SMI",
                    "planned_start_date": "2026-11-26 09:00:00",
                },
                sp_row,
            ],
        }
    )
    mr_rows = get_items_for_material_requests(
        pp.as_dict(),
        warehouses=[{"warehouse": "Raw Material Store - SMI"}, {"warehouse": "Bought-Out Parts Store - SMI"}],
    )
    for row in mr_rows:
        pp.append("mr_items", row)
    pp.insert(ignore_permissions=True)
    pp.submit()


def _seed_indiamart_note() -> None:
    note_title = "IndiaMART CRM Lead Integration - Setup"
    existing_notes = frappe.get_all(
        "Note",
        filters={"title": note_title},
        pluck="name",
        order_by="creation asc",
    )
    for dup_name in existing_notes[1:]:
        frappe.delete_doc("Note", dup_name, force=1, ignore_permissions=True)
    if existing_notes or frappe.db.exists("Note", note_title):
        return
    frappe.get_doc(
        {
            "doctype": "Note",
            "title": note_title,
            "public": 1,
            "content": (
                "<h3>IndiaMART Lead Push API -&gt; ERPNext CRM</h3>"
                "<p>IndiaMART Seller CRM Push API posts buyer enquiries directly into ERPNext:</p>"
                "<ul>"
                "<li><b>Endpoint:</b> <code>POST /api/method/cust_sm_erp.indiamart.push_lead</code></li>"
                "<li><b>Payload Mapping:</b> <code>SENDER_NAME -&gt; first_name</code>, "
                "<code>SENDER_COMPANY -&gt; company_name</code>, <code>SENDER_MOBILE -&gt; mobile_no</code>, "
                "<code>QUERY_PRODUCT_NAME + QUERY_MESSAGE -&gt; notes</code>, <code>utm_source = \"IndiaMART\"</code></li>"
                "<li><b>Lead Sources configured:</b> IndiaMART, Referral, Phone, Exhibition</li>"
                "<li><b>Examples in system:</b> Sri Murugan Sago Factory (Converted) and Kaveri Tapioca Products (Open Lead).</li>"
                "</ul>"
            ),
        }
    ).insert(ignore_permissions=True)


def seed_active_pipeline() -> None:
    """Idempotently seed open leads, active sales/work orders, receivables, production plan, and service schedules."""
    _ensure_woc_accounts()

    # 1. Active IndiaMART Lead
    if not frappe.db.exists("Lead", {"company_name": "Kaveri Tapioca Products", "utm_source": "IndiaMART"}):
        frappe.get_doc(
            {
                "doctype": "Lead",
                "first_name": "Karthikeyan",
                "last_name": "R",
                "company_name": "Kaveri Tapioca Products",
                "utm_source": "IndiaMART",
                "status": "Lead",
                "mobile_no": "9842977889",
                "email_id": "kaveritapioca@example.in",
                "city": "Rasipuram",
                "state": "Tamil Nadu",
                "country": "India",
                "notes": [
                    {
                        "note": "Enquiry from IndiaMART: Looking for Hot Air Dryer + Pulp Pressing Machine for Rasipuram unit."
                    }
                ],
            }
        ).insert(ignore_permissions=True)

    # 2. Open Sales Order + Active Work Order with Job Cards (Lakshmi Starch & Sago Mills)
    so2_name = frappe.db.get_value("Sales Order", {"customer": "Lakshmi Starch & Sago Mills", "docstatus": 1}, "name")
    if not so2_name:
        so2 = frappe.get_doc(
            {
                "doctype": "Sales Order",
                "company": COMPANY,
                "customer": "Lakshmi Starch & Sago Mills",
                "transaction_date": "2026-11-10",
                "delivery_date": "2026-12-15",
                "order_type": "Sales",
                "payment_terms_template": "Machinery Standard",
                "po_no": "LSSM/PO/26-108",
                "po_date": "2026-11-10",
                "items": [
                    {
                        "item_code": "FG-SP-01",
                        "qty": 1,
                        "rate": 700000,
                        "delivery_date": "2026-12-15",
                        "warehouse": "Finished Goods - SMI",
                    },
                    {
                        "item_code": "FG-HP-01",
                        "qty": 1,
                        "rate": 300000,
                        "delivery_date": "2026-12-15",
                        "warehouse": "Finished Goods - SMI",
                    },
                ],
            }
        )
        _apply_b2b_gst_details(so2, "Lakshmi Starch & Sago Mills", "Output GST In-state - SMI")
        so2.insert(ignore_permissions=True)
        so2.submit()
        so2_name = so2.name
    else:
        _repair_b2b_sales_doc("Sales Order", so2_name, "Lakshmi Starch & Sago Mills")

    wo2_name = frappe.db.get_value("Work Order", {"sales_order": so2_name, "docstatus": 1}, "name")
    if not wo2_name:
        so2_item = frappe.db.get_value(
            "Sales Order Item", {"parent": so2_name, "item_code": "FG-SP-01"}, "name"
        )
        _create_work_order_with_job_cards(
            item_code="FG-SP-01",
            qty=1,
            start_dt="2026-11-19",
            end_dt="2026-12-10",
            sales_order=so2_name,
            sales_order_item=so2_item,
            transfer_and_manufacture=False,
            complete_jc_limit=2,
        )
    else:
        wo2 = frappe.get_doc("Work Order", wo2_name)
        if wo2.status == "Not Started":
            _complete_job_cards(wo2, start_dt="2026-11-19", complete_jc_limit=2)

    # 3. Open Receivable Sales Invoice (Annai Javvarisi Industries)
    if not frappe.db.exists("Sales Invoice", {"customer": "Annai Javvarisi Industries", "docstatus": 1}):
        hp_qty = flt(
            frappe.db.get_value("Bin", {"item_code": "FG-HP-01", "warehouse": "Finished Goods - SMI"}, "actual_qty")
        )
        if hp_qty < 1:
            se_hp = frappe.get_doc(
                {
                    "doctype": "Stock Entry",
                    "stock_entry_type": "Material Receipt",
                    "company": COMPANY,
                    "posting_date": "2026-10-25",
                    "set_posting_time": 1,
                    "remarks": "Finished Root Storage Hopper in stock",
                    "items": [
                        {
                            "item_code": "FG-HP-01",
                            "qty": 1,
                            "t_warehouse": "Finished Goods - SMI",
                            "basic_rate": 195000,
                        }
                    ],
                }
            )
            se_hp.insert(ignore_permissions=True)
            se_hp.submit()

        si2 = frappe.get_doc(
            {
                "doctype": "Sales Invoice",
                "company": COMPANY,
                "customer": "Annai Javvarisi Industries",
                "posting_date": "2026-11-05",
                "due_date": "2026-12-05",
                "update_stock": 1,
                "items": [
                    {
                        "item_code": "FG-HP-01",
                        "qty": 1,
                        "rate": 300000,
                        "warehouse": "Finished Goods - SMI",
                        "cost_center": COST_CENTER,
                    }
                ],
            }
        )
        _apply_b2b_gst_details(si2, "Annai Javvarisi Industries", "Output GST In-state - SMI")
        si2.insert(ignore_permissions=True)
        si2.submit()
    else:
        for si2_name in frappe.get_all(
            "Sales Invoice",
            filters={"customer": "Annai Javvarisi Industries", "docstatus": 1},
            pluck="name",
        ):
            _repair_b2b_sales_doc("Sales Invoice", si2_name, "Annai Javvarisi Industries")

    # 4. Open Warranty Claim linked to FG-HP-01 serial number
    if not frappe.db.exists("Warranty Claim", {"customer": "Annai Javvarisi Industries", "item_code": "FG-HP-01"}):
        hp_serial = frappe.db.get_value("Serial No", {"item_code": "FG-HP-01"}, "name", order_by="creation desc")
        frappe.get_doc(
            {
                "doctype": "Warranty Claim",
                "company": COMPANY,
                "customer": "Annai Javvarisi Industries",
                "item_code": "FG-HP-01",
                "serial_no": hp_serial,
                "complaint_date": "2026-11-24",
                "status": "Open",
                "warranty_amc_status": "Under Warranty",
                "complaint": "Hopper discharge gate latch needs alignment adjustment before peak crushing shift.",
            }
        ).insert(ignore_permissions=True)

    # 5. Scrap stock, Maintenance Schedule, Production Plan, and IndiaMART Note
    _ensure_scrap_offcuts()
    _seed_maintenance_schedule()
    _seed_production_plan()
    _seed_indiamart_note()

    _commit_if_not_testing()


def seed_demo_user() -> None:
    """Idempotently configure sekar@smindustries-demo.in with password 'admin' and clean business roles."""
    if frappe.db.exists("User", DEMO_USER_EMAIL):
        user = frappe.get_doc("User", DEMO_USER_EMAIL)
        user.roles = [r for r in user.roles if r.role not in REMOVED_DEMO_USER_ROLES]
        existing_roles = {r.role for r in user.roles}
        for role in DEMO_USER_BUSINESS_ROLES:
            if role not in existing_roles and frappe.db.exists("Role", role):
                user.append("roles", {"role": role})
        user.enabled = 1
        user.save(ignore_permissions=True)
    else:
        user = frappe.get_doc(
            {
                "doctype": "User",
                "email": DEMO_USER_EMAIL,
                "first_name": "S",
                "last_name": "Sekar",
                "enabled": 1,
                "user_type": "System User",
                "send_welcome_email": 0,
            }
        )
        for role in DEMO_USER_BUSINESS_ROLES:
            if frappe.db.exists("Role", role):
                user.append("roles", {"role": role})
        user.insert(ignore_permissions=True)

    update_password(DEMO_USER_EMAIL, "admin")

    user_meta = frappe.get_meta("User")
    user_defaults = {}
    if user_meta.has_field("default_workspace") and frappe.db.exists("Workspace", "S M Industries"):
        user_defaults["default_workspace"] = "S M Industries"
    if user_meta.has_field("default_app"):
        user_defaults["default_app"] = "cust_sm_erp"
    if user_defaults:
        frappe.db.set_value("User", DEMO_USER_EMAIL, user_defaults)

    _commit_if_not_testing()


def seed_all() -> None:
    """Ensure master setup is installed, then idempotently seed all demo data."""
    if not (
        frappe.db.exists("Company", COMPANY)
        and frappe.db.exists("Item", "FG-SP-01")
        and frappe.db.exists("BOM", {"item": "FG-SP-01", "docstatus": 1})
        and frappe.db.exists("Print Format", "SM Industries Quotation")
    ):
        from cust_sm_erp.setup import after_install

        after_install()

    seed_parties()
    seed_opening_stock()
    seed_murugan_story()
    seed_active_pipeline()
    seed_demo_user()
    _commit_if_not_testing()
