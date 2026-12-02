// Copyright (c) 2026, Framras AS-Izmir and contributors
// For license information, please see license.txt

const CONTRACT = "trsbuts.trsbuts.doctype.tr_uts_service_contract.tr_uts_service_contract";

frappe.ui.form.on("TR UTS Service Contract", {
	refresh(frm) {
		if (frm.is_new()) return;
		if ((frm.doc.equipment || []).some((r) => r.status === "Bildirilmedi")) {
			frm.add_custom_button(__("Hizmet Sunum Bildir"), () =>
				frappe
					.call({ method: `${CONTRACT}.notify_service_provision`, args: { name: frm.doc.name }, freeze: true })
					.then(() => frm.reload_doc())
			);
		}
		if ((frm.doc.equipment || []).some((r) => r.status === "Hizmette")) {
			frm.add_custom_button(__("Cihazı Hizmetten Çek"), () => {
				const options = frm.doc.equipment
					.filter((r) => r.status === "Hizmette")
					.map((r) => ({ label: `${r.item_code} / ${r.serial_no}`, value: r.name }));
				frappe.prompt(
					{ fieldname: "row", fieldtype: "Select", label: __("Cihaz"), options, reqd: 1 },
					(v) =>
						frappe
							.call({
								method: `${CONTRACT}.end_service_provision`,
								args: { name: frm.doc.name, row_name: v.row },
								freeze: true,
							})
							.then(() => frm.reload_doc()),
					__("Hizmet Sunum Sonlandırma")
				);
			});
		}
	},
});
