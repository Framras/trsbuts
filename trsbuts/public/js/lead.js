frappe.ui.form.on("Lead", {
	check_uts_by_tax_id(frm) {
		frappe
			.call({ method: "trsbuts.api.lookup_party", args: { doctype: "Lead", name: frm.doc.name }, freeze: true })
			.then(() => frm.reload_doc());
	},
});
