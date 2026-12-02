// Copyright (c) 2026, Framras AS-Izmir and contributors
// For license information, please see license.txt

frappe.ui.form.on("TR UTS Movement", {
	refresh(frm) {
		const failed = (frm.doc.items || []).some((r) => r.status === "Hata" || r.status === "Bekliyor");
		if (frm.doc.docstatus === 1 && failed) {
			frm.add_custom_button(__("Yeniden Gönder"), () =>
				frappe
					.call({
						method: "trsbuts.trsbuts.doctype.tr_uts_movement.tr_uts_movement.retry",
						args: { name: frm.doc.name },
						freeze: true,
					})
					.then((r) => {
						frappe.show_alert(__("Gönderilen: {0}, hata: {1}", [r.message.sent, r.message.failed]));
						frm.reload_doc();
					})
			);
		}
		if (frm.doc.reference_doctype && frm.doc.reference_name) {
			frm.add_custom_button(__("Kaynak Belge"), () =>
				frappe.set_route("Form", frm.doc.reference_doctype, frm.doc.reference_name)
			);
		}
		frm.set_indicator_formatter("item_code", (doc) =>
			({ "Gönderildi": "green", "Hata": "red", "İptal Edildi": "gray" })[doc.status] || "orange"
		);
	},
});
