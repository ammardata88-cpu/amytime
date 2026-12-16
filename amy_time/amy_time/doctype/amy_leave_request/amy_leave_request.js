frappe.ui.form.on("Amy Leave Request", {
	refresh(frm) {
		if (frm.doc.balance_before && frm.doc.status !== "Approved") {
			frm.dashboard.set_headline(__("Balance before this request: {0}", [frm.doc.balance_before]));
		}
	},
});
