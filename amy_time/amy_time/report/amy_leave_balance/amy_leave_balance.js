frappe.query_reports["Amy Leave Balance"] = {
	filters: [
		{ fieldname: "on_date", label: __("As On"), fieldtype: "Date", default: frappe.datetime.get_today() },
		{ fieldname: "department", label: __("Department"), fieldtype: "Link", options: "Amy Department" },
		{ fieldname: "employee", label: __("Employee"), fieldtype: "Link", options: "Amy Employee" },
		{ fieldname: "leave_type", label: __("Leave Type"), fieldtype: "Link", options: "Amy Leave Type" },
	],
};
