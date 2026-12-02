// Copyright (c) 2019, Framras AS-Izmir and contributors
// For license information, please see license.txt

// Token checks on TR UTS Company Settings (unsaved tokens are sent once, never stored by the call).
function check(frm, test, token_field, result_field) {
	frappe
		.call({
			method: "trsbuts.api.test_integration",
			args: { company: frm.doc.company_name, test, token: frm.doc[token_field] },
			freeze: true,
		})
		.then((r) => frm.set_value(result_field, r.message));
}

frappe.ui.form.on("TR UTS Company Settings", {
	check_integration(frm) {
		check(frm, "real", "systemtoken", "result");
	},
	check_testsystemintegration(frm) {
		check(frm, "test", "testsystemtoken", "testsystemresult");
	},
});
