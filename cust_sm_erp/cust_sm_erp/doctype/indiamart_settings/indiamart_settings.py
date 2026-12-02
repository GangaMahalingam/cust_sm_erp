import frappe
from frappe.model.document import Document
from frappe.utils import get_url


class IndiaMARTSettings(Document):
	def onload(self):
		if not self.webhook_url:
			self.webhook_url = get_url("/api/method/cust_sm_erp.indiamart.push_lead")

	def validate(self):
		self.webhook_url = get_url("/api/method/cust_sm_erp.indiamart.push_lead")
