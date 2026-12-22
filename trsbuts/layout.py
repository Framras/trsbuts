"""Every trsbuts field of an ERPNext form stays in its own tab, "ÜTS" (``uts_tab``).

Frappe applies a saved field order (the ``field_order`` Property Setter, written by Customize Form and by
trebelge) before ``insert_after``. An order saved while the ÜTS fields sat elsewhere keeps them there and leaves
the new tab empty. After every migrate, such a form gets its complete field order written: the tab and its fields
as one block at the end of the tab its anchor is in, every other field where it is. Forms already right, however
the user arranged them, are not touched.
"""

import json

import frappe

from trsbuts.custom_fields import CUSTOM_FIELDS

TAB = "uts_tab"


def outside_tab(fields: list[tuple[str, str]], block: list[str]) -> list[str]:
	"""The fields of the block that are not under its tab in this (fieldname, fieldtype) order."""
	outside, current = [], None
	for fieldname, fieldtype in fields:
		if fieldtype == "Tab Break":
			current = fieldname
		if fieldname in block and current != TAB:
			outside.append(fieldname)
	return outside


def full_order(fields: list[tuple[str, str]], block: list[str], anchor: str) -> list[str]:
	"""Every field in its current order, the block moved to the end of the anchor's tab (or of the form)."""
	types = dict(fields)
	rest = [fieldname for fieldname, _ in fields if fieldname not in block]
	at = rest.index(anchor) + 1 if anchor in rest else len(rest)
	while at < len(rest) and types[rest[at]] != "Tab Break":
		at += 1
	return rest[:at] + [fieldname for fieldname in block if fieldname in types] + rest[at:]


def keep_uts_fields_in_tab() -> None:
	for doctype, custom_fields in CUSTOM_FIELDS.items():
		block = [field["fieldname"] for field in custom_fields]
		fields = [(df.fieldname, df.fieldtype) for df in frappe.get_meta(doctype, cached=False).fields]
		if not outside_tab(fields, block):
			continue
		order = json.dumps(full_order(fields, block, custom_fields[0]["insert_after"]), ensure_ascii=False)
		setter = frappe.db.get_value(
			"Property Setter",
			{"doc_type": doctype, "property": "field_order", "doctype_or_field": "DocType"},
			"name",
		)
		if setter:
			frappe.db.set_value("Property Setter", setter, "value", order)
		else:
			frappe.make_property_setter(
				{
					"doctype": doctype,
					"doctype_or_field": "DocType",
					"property": "field_order",
					"value": order,
					"property_type": "Data",
				},
				validate_fields_for_doctype=False,
			)
		frappe.clear_cache(doctype=doctype)
