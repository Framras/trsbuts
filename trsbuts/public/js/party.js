// Customer / Supplier: find the ÜTS institution number (KRN) by tax number.
["Customer", "Supplier"].forEach((doctype) =>
	frappe.ui.form.on(doctype, {
		uts_lookup(frm) {
			if (frm.is_dirty()) {
				frappe.msgprint(__("Önce kaydedin."));
				return;
			}
			frappe
				.call({ method: "trsbuts.api.lookup_party", args: { doctype, name: frm.doc.name }, freeze: true })
				.then(() => frm.reload_doc());
		},
	})
);
