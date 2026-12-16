frappe.query_reports["Amy Payroll Register"] = {
	filters: [
		{ fieldname: "payroll_run", label: __("Payroll Run"), fieldtype: "Link", options: "Amy Payroll Run" },
		{ fieldname: "from_date", label: __("From"), fieldtype: "Date" },
		{ fieldname: "to_date", label: __("To"), fieldtype: "Date" },
		{ fieldname: "department", label: __("Department"), fieldtype: "Link", options: "Amy Department" },
		{ fieldname: "employee", label: __("Employee"), fieldtype: "Link", options: "Amy Employee" },
		{ fieldname: "status", label: __("Status"), fieldtype: "Select", options: "\nDraft\nApproved\nPaid" },
	],
};
