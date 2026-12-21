"""The ÜTS fields of Customer and Supplier sit in their own tab, right after the Tax tab."""

import frappe
from frappe.model.meta import Meta
from frappe.tests import IntegrationTestCase

from trsbuts.custom_fields import CUSTOM_FIELDS, OBSOLETE_CUSTOM_FIELDS


def _standard_order(doctype: str) -> list[str]:
	"""The field order of the DocType's own JSON file, without any site's Customize Form changes."""
	name = frappe.scrub(doctype)
	module = frappe.db.get_value("DocType", doctype, "module")
	return frappe.get_file_json(frappe.get_module_path(module, "doctype", name, f"{name}.json"))["field_order"]


def _tabs(doctype: str, saved_order: bool) -> dict[str, list[str]]:
	"""The fields of each tab, with trsbuts's fields laid out by Frappe's own ordering: the standard one, or with
	the site's saved field order (Customize Form), which may lack tabs ERPNext added later."""
	meta = Meta(doctype)
	if not saved_order:
		standard = _standard_order(doctype)
		meta.fields.sort(key=lambda df: standard.index(df.fieldname) if df.fieldname in standard else len(standard))
		meta.__dict__.pop("field_order", None)
	names = {df.fieldname for df in meta.fields}
	for field in CUSTOM_FIELDS[doctype]:
		if field["fieldname"] not in names:
			meta.append("fields", {**field, "is_custom_field": 1})
	meta.__dict__.pop("_fields", None)
	meta.sort_fields()
	tabs, current = {}, "__first__"
	for df in meta.fields:
		if df.fieldtype == "Tab Break":
			current = df.fieldname
		tabs.setdefault(current, []).append(df.fieldname)
	return tabs


UTS_TAB = ["uts_tab", "uts_institution_no", "uts_party_profile", "uts_lookup"]


class TestPartyTab(IntegrationTestCase):
	def test_uts_tab_follows_the_tax_tab(self):
		for doctype in ("Customer", "Supplier"):
			with self.subTest(doctype=doctype):
				tabs = _tabs(doctype, saved_order=False)
				standard = set(_standard_order(doctype))
				order = list(tabs)
				# Only other apps' tabs (e.g. trebelge's e-Belge) may sit between the Tax tab and the ÜTS tab.
				between = order[order.index("tax_tab") + 1 : order.index("uts_tab")]
				self.assertGreater(order.index("uts_tab"), order.index("tax_tab"))
				self.assertFalse(standard & set(between), between)
				self.assertEqual(tabs["uts_tab"], UTS_TAB)

	def test_uts_fields_stay_in_their_own_tab_with_a_saved_order(self):
		for doctype in ("Customer", "Supplier"):
			with self.subTest(doctype=doctype):
				tabs = _tabs(doctype, saved_order=True)
				self.assertEqual(tabs.get("uts_tab"), UTS_TAB)

	def test_old_section_is_removed(self):
		for doctype in ("Customer", "Supplier"):
			self.assertIn(f"{doctype}-uts_section", OBSOLETE_CUSTOM_FIELDS)
			self.assertNotIn("uts_section", [f["fieldname"] for f in CUSTOM_FIELDS[doctype]])
