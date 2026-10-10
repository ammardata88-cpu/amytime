frappe.listview_settings["Amy Daily Record"] = {
	add_fields: ["status"],
	get_indicator(doc) {
		const map = {
			Present: ["Present", "green"],
			Late: ["Late", "orange"],
			Incomplete: ["Incomplete", "yellow"],
			Absent: ["Absent", "red"],
			"Off Day": ["Off Day", "gray"],
			"On Leave": ["On Leave", "blue"],
		};
		const m = map[doc.status];
		return m ? [__(m[0]), m[1], "status,=," + doc.status] : null;
	},
};
