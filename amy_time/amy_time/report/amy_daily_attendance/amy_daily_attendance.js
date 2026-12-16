frappe.query_reports["Amy Daily Attendance"] = {
	filters: [
		{
			fieldname: "from_date",
			label: __("From Date"),
			fieldtype: "Date",
			default: frappe.datetime.add_days(frappe.datetime.get_today(), -7),
			reqd: 1,
		},
		{
			fieldname: "to_date",
			label: __("To Date"),
			fieldtype: "Date",
			default: frappe.datetime.get_today(),
			reqd: 1,
		},
		{ fieldname: "department", label: __("Department"), fieldtype: "Link", options: "Amy Department" },
		{ fieldname: "employee", label: __("Employee"), fieldtype: "Link", options: "Amy Employee" },
		{
			fieldname: "status",
			label: __("Status"),
			fieldtype: "Select",
			options: "\nPresent\nLate\nIncomplete\nAbsent\nOff Day\nOn Leave",
		},
	],
};
