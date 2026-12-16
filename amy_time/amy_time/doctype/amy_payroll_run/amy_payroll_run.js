frappe.ui.form.on("Amy Payroll Run", {
	refresh(frm) {
		if (frm.is_new()) return;
		const act = (label, method, args, confirmMsg) =>
			frm.add_custom_button(label, () => {
				const go = () => frm.call(method, args || {}).then((r) => {
					const m = r.message || {};
					if (m.failed && m.failed.length) {
						frappe.msgprint({ title: __("Some employees were skipped"), indicator: "orange",
							message: m.failed.map(frappe.utils.escape_html).join("<br>") });
					}
					frm.reload_doc();
				});
				confirmMsg ? frappe.confirm(confirmMsg, go) : go();
			}, __("Actions"));
		const s = frm.doc.status;
		if (s === "Draft" || s === "Slips Generated") act(__("Generate Slips"), "generate_slips");
		if (s === "Slips Generated") act(__("Approve Run"), "approve", null,
			__("Approve every draft slip? The employees are notified."));
		if (s === "Approved") frm.add_custom_button(__("Mark as Paid"), () =>
			frappe.prompt({ fieldname: "payment_date", fieldtype: "Date", label: __("Payment Date"),
				default: frappe.datetime.get_today(), reqd: 1 },
				(v) => frm.call("mark_paid", { payment_date: v.payment_date }).then(() => frm.reload_doc()),
				__("Payment Date")), __("Actions"));
		if (s !== "Paid" && s !== "Cancelled") act(__("Cancel Run"), "cancel_run", null,
			__("Cancel this run and its slips?"));
		if (s !== "Draft") frm.add_custom_button(__("Salary Slips"), () =>
			frappe.set_route("List", "Amy Salary Slip", { payroll_run: frm.doc.name }));
	},
});
