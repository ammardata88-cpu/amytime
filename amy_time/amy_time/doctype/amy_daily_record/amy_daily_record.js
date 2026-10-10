frappe.ui.form.on("Amy Daily Record", {
	refresh(frm) {
		if (frm.is_new()) return;
		frm.add_custom_button(__("Recalculate"), () =>
			frm.call("recalculate").then(() => frm.reload_doc())
		);
		frm.add_custom_button(__("Punches of the Day"), () =>
			frappe.set_route("List", "Amy Punch", {
				employee: frm.doc.employee,
				attendance_date: frm.doc.date,
			})
		);
	},
});
