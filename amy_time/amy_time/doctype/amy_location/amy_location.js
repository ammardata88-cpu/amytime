// Keep latitude / longitude in sync with the map picker (Geolocation field) and offer
// a "use my current position" shortcut.
frappe.ui.form.on("Amy Location", {
	refresh(frm) {
		frm.add_custom_button(__("Use My Current Position"), () => {
			if (!navigator.geolocation) {
				frappe.msgprint(__("Geolocation is not available in this browser."));
				return;
			}
			navigator.geolocation.getCurrentPosition(
				(pos) => {
					frm.set_value("latitude", pos.coords.latitude);
					frm.set_value("longitude", pos.coords.longitude);
				},
				() => frappe.msgprint(__("Could not read your position. Allow location access and try again.")),
				{ enableHighAccuracy: true, timeout: 15000 }
			);
		});
	},

	map(frm) {
		let value = frm.doc.map;
		if (!value) return;
		try {
			const geo = typeof value === "string" ? JSON.parse(value) : value;
			const feature = (geo.features || []).find((f) => f.geometry && f.geometry.type === "Point");
			if (!feature) return;
			const [lng, lat] = feature.geometry.coordinates;
			frm.set_value("latitude", lat);
			frm.set_value("longitude", lng);
			const radius = feature.properties && feature.properties.radius;
			if (radius) frm.set_value("radius_m", Math.round(radius));
		} catch (e) {
			/* ignore malformed map values */
		}
	},
});
