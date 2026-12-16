frappe.query_reports["Amy Expiring Documents"] = {
	filters: [
		{ fieldname: "days", label: __("Within (days)"), fieldtype: "Int", default: 60 },
		{ fieldname: "department", label: __("Department"), fieldtype: "Link", options: "Amy Department" },
	],
	formatter(value, row, column, data, default_formatter) {
		value = default_formatter(value, row, column, data);
		if (column.fieldname === "days_left" && data && data.days_left < 0) {
			value = `<span style="color:var(--red-500);font-weight:600">${value}</span>`;
		}
		return value;
	},
};
