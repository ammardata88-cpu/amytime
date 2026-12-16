frappe.ui.form.on("Amy Employment Contract", {
	refresh(frm) {
		if (frm.doc.status === "Active") {
			frm.dashboard.set_headline(
				__("Active contract. To change the salary create a new contract from the new start date.")
			);
		}
		if (frm.doc.status !== "Draft" && !frm.is_new()) return;
		frm.add_custom_button(__("Fill From Structure"), () => {
			if (!frm.doc.salary_structure) return frappe.msgprint(__("Choose a salary structure first."));
			frappe.prompt(
				{ fieldname: "basic", fieldtype: "Currency", label: __("Basic Salary"), reqd: 1 },
				(v) => frm.call("fill_from_structure", { basic: v.basic }).then((r) => {
					if (r.message) frappe.model.sync(r.message), frm.refresh();
				}),
				__("Basic Salary")
			);
		});
	},
});
