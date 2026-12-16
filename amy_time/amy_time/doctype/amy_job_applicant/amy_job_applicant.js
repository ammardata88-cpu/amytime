frappe.ui.form.on("Amy Job Applicant", {
	refresh(frm) {
		if (frm.is_new() || frm.doc.employee) return;
		if (["Offer", "Hired"].includes(frm.doc.status)) {
			frm.add_custom_button(__("Create Employee"), () =>
				frappe.confirm(__("Create an employee file for this applicant?"), () =>
					frm.call("create_employee").then((r) => {
						frm.reload_doc();
						if (r.message) frappe.set_route("Form", "Amy Employee", r.message);
					})));
		}
	},
});
