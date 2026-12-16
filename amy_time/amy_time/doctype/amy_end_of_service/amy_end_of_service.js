frappe.ui.form.on("Amy End of Service", {
	refresh(frm) {
		if (frm.doc.status !== "Draft") frm.disable_form();
	},
	employee(frm) {
		if (frm.is_new()) { frm.set_value({ last_wage: 0, outstanding_advances: 0, unused_leave_days: null }); }
	},
	last_working_date(frm) {
		if (frm.is_new()) { frm.set_value({ last_wage: 0, unused_leave_days: null }); }
	},
});
