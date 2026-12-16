frappe.ui.form.on("Amy Salary Slip", {
	refresh(frm) {
		const colour = { Draft: "orange", Approved: "blue", Paid: "green", Cancelled: "red" }[frm.doc.status];
		if (colour) frm.page.set_indicator(__(frm.doc.status), colour);
		if (frm.doc.warnings) frm.dashboard.set_headline(frappe.utils.escape_html(frm.doc.warnings));
		const lock = frm.doc.status !== "Draft" && !frm.is_new();
		frm.set_df_property("lines", "read_only", lock ? 1 : 0);
		if (!frm.is_new()) frm.add_custom_button(__("Print"), () => frm.print_doc());
	},
});
