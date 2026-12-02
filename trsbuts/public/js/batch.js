frappe.ui.form.on("Batch", {
	check_uts_by_vendor_batch(frm) {
		frappe
			.call({ method: "trsbuts.api.refresh_batch", args: { batch: frm.doc.name }, freeze: true })
			.then(() => frm.reload_doc());
	},
});
