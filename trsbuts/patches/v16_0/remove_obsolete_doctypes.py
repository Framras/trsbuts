"""Doctypes removed in 16.0: GTK (Gönüllü Takip Kapsamı) no longer exists in ÜTS, the usage child table
was unused, and TR UTS Country Reference Code is replaced by TR UTS Country."""

import frappe

OBSOLETE = ["TR UTS Voluntary Tracking Scope", "TR UTS Usage Notification", "TR UTS Country Reference Code"]


def execute():
	for doctype in OBSOLETE:
		if frappe.db.exists("DocType", doctype):
			frappe.delete_doc("DocType", doctype, ignore_missing=True, force=True)
	for name in ("Lead-hub_sync_id", "Country-edi_xml_reference_code", "Batch-üts_bilgileri"):
		if frappe.db.exists("Custom Field", name):
			frappe.delete_doc("Custom Field", name, force=True)
