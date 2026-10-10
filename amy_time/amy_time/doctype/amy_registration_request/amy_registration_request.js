frappe.ui.form.on("Amy Registration Request", {
	refresh(frm) {
		if (frm.is_new() || frm.doc.status !== "Pending") return;

		if (frm.doc.duplicate_of) {
			frm.dashboard.add_comment(
				__("Warning: this face matches employee <b>{0}</b> (score {1}). Compare the photos before approving.", [
					frm.doc.duplicate_of,
					flt(frm.doc.duplicate_distance, 3),
				]),
				"red",
				true
			);
		}

		const approve = (ignore_duplicate) =>
			frm.call("approve", { ignore_duplicate }).then(() => frm.reload_doc());

		frm.add_custom_button(__("Approve"), () => {
			if (frm.doc.duplicate_of) {
				frappe.confirm(
					__("The face matches another employee. Approve anyway?"),
					() => approve(1)
				);
			} else {
				approve(0);
			}
		}).addClass("btn-primary");

		frm.add_custom_button(__("Reject"), () => {
			frappe.prompt(
				{ fieldname: "reason", fieldtype: "Small Text", label: __("Rejection Reason") },
				(v) => frm.call("reject", { reason: v.reason }).then(() => frm.reload_doc()),
				__("Reject Request")
			);
		});
	},
});
