frappe.ui.form.on("Item", {
	uts_fetch_product(frm) {
		frappe
			.call({ method: "trsbuts.api.fetch_item_product", args: { item_code: frm.doc.name }, freeze: true })
			.then((r) => {
				const p = r.message || {};
				frappe.msgprint({
					title: __("ÜTS Ürün Bilgisi"),
					message: [
						[__("Marka"), p.markaAdi],
						[__("Model / Versiyon"), p.versiyonModel],
						[__("Etiket Adı"), p.etiketAdi],
						[__("Ürün Tipi"), p.urunTipi],
						[__("İthal / İmal"), p.ithalImalBilgisi],
					],
					as_table: true,
				});
				frm.reload_doc();
			});
	},
});
