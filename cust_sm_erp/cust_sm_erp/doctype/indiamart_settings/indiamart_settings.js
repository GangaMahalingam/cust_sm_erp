frappe.ui.form.on("IndiaMART Settings", {
	refresh(frm) {
		frm.dashboard.clear_headline();
		frm.dashboard.set_headline(
			__(
				"Live Push Webhook active at <code>{0}</code>. Use <b>Simulate Sample IndiaMART Lead</b> during the demo to capture a live enquiry into ERPNext CRM.",
				[frappe.utils.escape_html(frm.doc.webhook_url || "/api/method/cust_sm_erp.indiamart.push_lead")]
			),
			"blue"
		);

		frm.add_custom_button(__("Simulate Sample IndiaMART Lead"), () => {
			const randomId = "IM-2026-" + Math.floor(100000 + Math.random() * 899999);
			const d = new frappe.ui.Dialog({
				title: __("Simulate Incoming IndiaMART Buyer Enquiry"),
				fields: [
					{
						label: __("IndiaMART Query ID"),
						fieldname: "UNIQUE_QUERY_ID",
						fieldtype: "Data",
						default: randomId,
						reqd: 1,
					},
					{
						label: __("Buyer Name"),
						fieldname: "SENDER_NAME",
						fieldtype: "Data",
						default: "Ramesh Kumar",
						reqd: 1,
					},
					{
						label: __("Company / Sago Mill Name"),
						fieldname: "SENDER_COMPANY",
						fieldtype: "Data",
						default: "Kongu Sago Mills",
						reqd: 1,
					},
					{
						label: __("Mobile Number"),
						fieldname: "SENDER_MOBILE",
						fieldtype: "Data",
						default: "9842712345",
						reqd: 1,
					},
					{
						label: __("City"),
						fieldname: "SENDER_CITY",
						fieldtype: "Data",
						default: "Namakkal",
					},
					{
						label: __("State"),
						fieldname: "SENDER_STATE",
						fieldtype: "Data",
						default: "Tamil Nadu",
					},
					{
						label: __("Machine Required"),
						fieldname: "QUERY_PRODUCT_NAME",
						fieldtype: "Data",
						default: "Tapioca Skin Peeler Machine",
						reqd: 1,
					},
					{
						label: __("Buyer Message"),
						fieldname: "QUERY_MESSAGE",
						fieldtype: "Small Text",
						default: "Need quotation for 1x SS304 Tapioca Skin Peeler and 1x Root Washer for our Attur unit.",
					},
				],
				primary_action_label: __("Send IndiaMART Lead to ERPNext"),
				primary_action(values) {
					frappe.call({
						method: "cust_sm_erp.indiamart.push_lead",
						args: values,
						freeze: true,
						freeze_message: __("Receiving IndiaMART enquiry..."),
						callback(r) {
							d.hide();
							const leadName = r.message && r.message.lead;
							if (leadName) {
								frappe.show_alert({
									message: __(
										'IndiaMART Lead created: <a href="/desk/sm-selling/lead/{0}"><b>{0}</b></a>',
										[leadName]
									),
									indicator: "green",
								});
								frappe.set_route("Form", "Lead", leadName);
							}
						},
					});
				},
			});
			d.show();
		}).addClass("btn-primary");

		frm.add_custom_button(__("Sync Leads Now (Pull API)"), () => {
			frappe.call({
				method: "cust_sm_erp.indiamart.sync_indiamart_leads",
				freeze: true,
				freeze_message: __("Syncing from IndiaMART Pull API..."),
				callback(r) {
					frm.reload_doc();
					const msg = r.message || {};
					frappe.msgprint({
						title: __("IndiaMART Sync"),
						indicator: msg.status === "ok" ? "green" : "orange",
						message: frappe.utils.escape_html(msg.message || JSON.stringify(msg)),
					});
				},
			});
		});

		frm.add_custom_button(__("View IndiaMART Leads"), () => {
			frappe.set_route("List", "Lead", { utm_source: "IndiaMART" });
		});
	},
});
