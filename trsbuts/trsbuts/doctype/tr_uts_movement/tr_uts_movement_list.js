frappe.listview_settings["TR UTS Movement"] = {
	add_fields: ["status"],
	get_indicator(doc) {
		const colors = {
			"Taslak": "gray",
			"Kuyrukta": "orange",
			"Gönderildi": "green",
			"Kısmen Gönderildi": "yellow",
			"Hata": "red",
			"İptal Edildi": "gray",
		};
		return [__(doc.status), colors[doc.status] || "gray", "status,=," + doc.status];
	},
};
