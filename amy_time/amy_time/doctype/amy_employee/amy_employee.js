frappe.ui.form.on("Amy Employee", {
	refresh(frm) {
		if (frm.is_new()) return;

		if (frm.doc.status === "Pending Activation" && frm.doc.activation_code) {
			frm.dashboard.add_comment(
				__("Activation code: <b style='font-size:1.3em;letter-spacing:2px'>{0}</b> — give it to the employee together with the username and the portal link ({1}).", [
					frm.doc.activation_code,
					`${window.location.origin}/amy-time`,
				]),
				"blue",
				true
			);
		}

		const call = (method, confirm_msg, done) => {
			const run = () => frm.call(method).then((r) => { frm.reload_doc(); done && done(r); });
			confirm_msg ? frappe.confirm(confirm_msg, run) : run();
		};

		if (frm.doc.status === "Pending Activation") {
			frm.add_custom_button(__("New Activation Code"), () => call("regenerate_activation_code"), __("Actions"));
		}
		frm.add_custom_button(
			__("Reset Password"),
			() => call("reset_password", __("The employee will have to activate again with a new code. Continue?")),
			__("Actions")
		);
		if (frm.doc.face_status === "Enrolled") {
			frm.add_custom_button(
				__("Reset Face"),
				() => call("reset_face", __("The enrolled face will be deleted. The employee must enroll again. Continue?")),
				__("Actions")
			);
		}
		if (frm.doc.locked_until) {
			frm.add_custom_button(__("Unlock Account"), () => call("unlock"), __("Actions"));
		}
		frm.add_custom_button(__("Punches"), () => frappe.set_route("List", "Amy Punch", { employee: frm.doc.name }), __("View"));
		frm.add_custom_button(__("Daily Records"), () => frappe.set_route("List", "Amy Daily Record", { employee: frm.doc.name }), __("View"));
		frm.add_custom_button(__("Devices"), () => frappe.set_route("List", "Amy Device", { employee: frm.doc.name }), __("View"));
	},
});
