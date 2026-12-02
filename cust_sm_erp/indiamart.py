"""IndiaMART Seller CRM Push & Pull API integration endpoints for cust_sm_erp."""

import hmac

import frappe
import requests
from frappe.utils import add_to_date, format_datetime, get_url, now_datetime

INDIAMART_PULL_URL = "https://mapi.indiamart.com/wservce/crm/crmListing/v2/"


def _extract_payload(kwargs: dict) -> dict:
	"""Merge top-level kwargs with optional IndiaMART RESPONSE wrapper."""
	payload = dict(kwargs)
	payload.pop("cmd", None)
	response_obj = payload.get("RESPONSE")
	if isinstance(response_obj, dict):
		merged = dict(response_obj)
		merged.update({k: v for k, v in payload.items() if k != "RESPONSE"})
		return merged
	return payload


def _pick_first(payload: dict, *keys: str) -> str:
	for key in keys:
		val = payload.get(key)
		if val is not None and str(val).strip():
			return str(val).strip()
	return ""


def _split_name(full_name: str) -> tuple[str, str]:
	parts = full_name.strip().split(None, 1)
	if len(parts) == 2:
		return parts[0], parts[1]
	return parts[0], ""


def _find_existing_lead(unique_query_id: str) -> str | None:
	marker = f"IndiaMART Query ID: {unique_query_id}"
	parent = frappe.db.get_value(
		"CRM Note",
		{"parenttype": "Lead", "note": ["like", f"%{marker}%"]},
		"parent",
	)
	if parent and frappe.db.exists("Lead", parent):
		return parent
	return None


def _verify_guest_token(payload: dict) -> None:
	"""Validate shared ?token= secret when called as Guest without an ERPNext session."""
	if frappe.session.user != "Guest":
		return
	if not frappe.db.exists("DocType", "IndiaMART Settings"):
		frappe.throw("Authentication required", frappe.AuthenticationError)
	settings = frappe.get_single("IndiaMART Settings")
	secret = settings.get_password("webhook_secret", raise_exception=False) or ""
	provided = _pick_first(payload, "token") or frappe.form_dict.get("token") or ""
	if not secret or not hmac.compare_digest(str(secret), str(provided)):
		frappe.throw("Invalid or missing IndiaMART webhook token", frappe.AuthenticationError)


@frappe.whitelist(allow_guest=True)
def push_lead(**kwargs):
	"""Accept IndiaMART Seller CRM Push API or standard Lead payload and create an ERPNext Lead."""
	payload = _extract_payload(kwargs)
	_verify_guest_token(payload)

	unique_query_id = _pick_first(payload, "UNIQUE_QUERY_ID", "unique_query_id")
	if unique_query_id:
		existing = _find_existing_lead(unique_query_id)
		if existing:
			return {"status": "ok", "lead": existing}

	if not frappe.db.exists("UTM Source", "IndiaMART"):
		frappe.get_doc({"doctype": "UTM Source", "name": "IndiaMART"}).insert(ignore_permissions=True)

	company_name = _pick_first(payload, "SENDER_COMPANY", "company_name")
	first_name = _pick_first(payload, "first_name")
	last_name = _pick_first(payload, "last_name")
	if not first_name:
		sender_name = _pick_first(payload, "SENDER_NAME", "lead_name", "name")
		if sender_name:
			first_name, parsed_last = _split_name(sender_name)
			if not last_name:
				last_name = parsed_last
		else:
			first_name = company_name or "IndiaMART Buyer"

	mobile_no = _pick_first(payload, "SENDER_MOBILE", "mobile_no", "phone")
	email_id = _pick_first(payload, "SENDER_EMAIL", "email_id", "email")
	city = _pick_first(payload, "SENDER_CITY", "city")
	state = _pick_first(payload, "SENDER_STATE", "state")
	country = _pick_first(payload, "country", "SENDER_COUNTRY_ISO") or "India"
	if len(country) == 2 and country.upper() == "IN":
		country = "India"

	product_name = _pick_first(payload, "QUERY_PRODUCT_NAME", "product_name")
	query_message = _pick_first(payload, "QUERY_MESSAGE", "message", "notes", "description")

	note_parts = []
	if product_name:
		note_parts.append(f"Product: {product_name}")
	if query_message:
		note_parts.append(query_message)
	if unique_query_id:
		note_parts.append(f"[IndiaMART Query ID: {unique_query_id}]")

	lead_data = {
		"doctype": "Lead",
		"first_name": first_name,
		"utm_source": "IndiaMART",
		"status": "Lead",
		"request_type": "Product Enquiry",
		"country": country,
	}
	if last_name:
		lead_data["last_name"] = last_name
	if company_name:
		lead_data["company_name"] = company_name
	if mobile_no:
		lead_data["mobile_no"] = mobile_no
	if email_id:
		lead_data["email_id"] = email_id
	if city:
		lead_data["city"] = city
	if state:
		lead_data["state"] = state
	if note_parts:
		lead_data["notes"] = [{"note": "\n".join(note_parts)}]

	doc = frappe.get_doc(lead_data)
	doc.insert(ignore_permissions=(frappe.session.user == "Guest"))
	return {"status": "ok", "lead": doc.name}


def _update_sync_status(status_text: str, synced_at=None) -> None:
	if not frappe.db.exists("DocType", "IndiaMART Settings"):
		return
	frappe.db.set_single_value("IndiaMART Settings", "last_sync_status", status_text)
	if synced_at is not None:
		frappe.db.set_single_value("IndiaMART Settings", "last_synced_at", synced_at)


@frappe.whitelist()
def sync_indiamart_leads(from_date: str | None = None, to_date: str | None = None):
	"""Fetch recent enquiries via IndiaMART CRM Pull API v2 using the configured CRM key."""
	frappe.only_for(("System Manager", "Sales Manager", "Sales User"))
	settings = frappe.get_single("IndiaMART Settings")
	if not settings.enabled:
		return {"status": "disabled", "created": 0, "message": "IndiaMART Lead Sync is disabled."}

	crm_key = settings.get_password("crm_key", raise_exception=False) or ""
	if not crm_key.strip():
		msg = (
			"No IndiaMART CRM Pull API Key is entered yet. Paste the CRM Key from IndiaMART "
			"Seller Panel -> CRM API to pull live leads, or use 'Simulate Sample IndiaMART Lead' for the demo."
		)
		_update_sync_status(msg)
		return {"status": "not_configured", "created": 0, "message": msg}

	now_dt = now_datetime()
	start_dt = from_date or settings.last_synced_at or add_to_date(now_dt, days=-1)
	end_dt = to_date or now_dt
	params = {
		"glusr_crm_key": crm_key.strip(),
		"start_time": format_datetime(start_dt, "dd-MMM-yyyyHH:mm:ss") if not isinstance(start_dt, str) else start_dt,
		"end_time": format_datetime(end_dt, "dd-MMM-yyyyHH:mm:ss") if not isinstance(end_dt, str) else end_dt,
	}
	try:
		resp = requests.get(INDIAMART_PULL_URL, params=params, timeout=15)
		resp.raise_for_status()
		data = resp.json()
	except Exception as exc:
		msg = f"IndiaMART Pull API error: {exc}"
		_update_sync_status(msg)
		return {"status": "error", "created": 0, "message": msg}

	if str(data.get("STATUS") or "").upper() != "SUCCESS":
		msg = data.get("MESSAGE") or f"IndiaMART returned status: {data.get('STATUS')}"
		_update_sync_status(msg)
		return {"status": "error", "created": 0, "message": msg}

	rows = data.get("RESPONSE") or []
	created = 0
	for row in rows:
		if not isinstance(row, dict):
			continue
		uid = _pick_first(row, "UNIQUE_QUERY_ID", "unique_query_id")
		existed = bool(uid and _find_existing_lead(uid))
		push_lead(**row)
		if not existed:
			created += 1

	msg = f"Fetched {len(rows)} enquiries from IndiaMART; created {created} new Lead(s)."
	_update_sync_status(msg, synced_at=now_dt)
	return {"status": "ok", "fetched": len(rows), "created": created, "message": msg}


def scheduled_sync() -> None:
	"""Scheduler hook: pull IndiaMART leads when enabled and CRM Key is configured."""
	if not frappe.db.exists("DocType", "IndiaMART Settings"):
		return
	settings = frappe.get_single("IndiaMART Settings")
	if settings.enabled and (settings.get_password("crm_key", raise_exception=False) or "").strip():
		sync_indiamart_leads()


@frappe.whitelist()
def get_integration_info():
	"""Return IndiaMART Seller CRM Push API endpoint metadata for demo display."""
	endpoint = "/api/method/cust_sm_erp.indiamart.push_lead"
	return {
		"endpoint": endpoint,
		"url": get_url(endpoint),
		"method": "POST",
		"auth": "Frappe API Key & Secret (Authorization: token <api_key>:<api_secret>)",
		"utm_source": "IndiaMART",
		"idempotency_key": "UNIQUE_QUERY_ID",
		"field_mapping": {
			"SENDER_NAME": "first_name / last_name",
			"SENDER_COMPANY": "company_name",
			"SENDER_MOBILE": "mobile_no",
			"SENDER_EMAIL": "email_id",
			"SENDER_CITY": "city",
			"SENDER_STATE": "state",
			"QUERY_PRODUCT_NAME": "notes (Product)",
			"QUERY_MESSAGE": "notes (Message)",
			"UNIQUE_QUERY_ID": "notes (Idempotency marker)",
		},
		"sample_payload": {
			"UNIQUE_QUERY_ID": "IM-2026-8841201",
			"SENDER_NAME": "Ramesh Kumar",
			"SENDER_COMPANY": "Kongu Sago Mills",
			"SENDER_MOBILE": "+91-9842712345",
			"SENDER_EMAIL": "ramesh@kongusago.in",
			"SENDER_CITY": "Namakkal",
			"SENDER_STATE": "Tamil Nadu",
			"QUERY_PRODUCT_NAME": "Tapioca Skin Peeler Machine",
			"QUERY_MESSAGE": "Need quotation for 1x SS304 Tapioca Skin Peeler and 1x Root Washer.",
		},
	}
