frappe.ui.form.on("Amy Rejected Punch", {
	refresh(frm) {
		if (frm.is_new() || frm.doc.review_status !== "Open") return;
		frm.add_custom_button(__("Accept as Punch"), () => {
			frappe.confirm(__("Create an approved punch at the original time?"), () =>
				frm.call("accept").then(() => frm.reload_doc())
			);
		}).addClass("btn-primary");
		frm.add_custom_button(__("Dismiss"), () => frm.call("dismiss").then(() => frm.reload_doc()));
	},
});
