"""The ÜTS fields of every form sit in their own tab, never inside another one."""

import json
from unittest.mock import patch

import frappe
from frappe.model.meta import Meta
from frappe.tests import IntegrationTestCase

from trsbuts import layout
from trsbuts.custom_fields import CUSTOM_FIELDS, OBSOLETE_CUSTOM_FIELDS


def _standard_order(doctype: str) -> list[str]:
	"""The field order of the DocType's own JSON file, without any site's Customize Form changes."""
	name = frappe.scrub(doctype)
	module = frappe.db.get_value("DocType", doctype, "module")
	return frappe.get_file_json(frappe.get_module_path(module, "doctype", name, f"{name}.json"))[
		"field_order"
	]


def _meta(doctype: str, saved_order: list[str] | None = None) -> Meta:
	"""The form with trsbuts's fields, laid out by Frappe's own ordering from ERPNext's order or a saved one."""
	meta = Meta(doctype)
	standard = _standard_order(doctype)
	own = {field["fieldname"] for field in CUSTOM_FIELDS[doctype]} | {"uts_section"}
	meta.fields = [df for df in meta.fields if df.fieldname not in own]
	meta.fields.sort(
		key=lambda df: standard.index(df.fieldname) if df.fieldname in standard else len(standard)
	)
	for field in CUSTOM_FIELDS[doctype]:
		meta.append("fields", {**field, "is_custom_field": 1})
	meta.__dict__.pop("field_order", None)
	if saved_order:
		meta.field_order = json.dumps(saved_order)
	meta.__dict__.pop("_fields", None)
	meta.sort_fields()
	return meta


def _fields(meta: Meta) -> list[tuple[str, str]]:
	return [(df.fieldname, df.fieldtype) for df in meta.fields]


def _tabs(fields: list[tuple[str, str]]) -> dict[str, list[str]]:
	tabs, current = {}, "__first__"
	for fieldname, fieldtype in fields:
		if fieldtype == "Tab Break":
			current = fieldname
		tabs.setdefault(current, []).append(fieldname)
	return tabs


def _block(doctype: str) -> list[str]:
	return [field["fieldname"] for field in CUSTOM_FIELDS[doctype]]


def _form_is(doctype: str, meta: Meta):
	"""frappe.get_meta answers this layout for the doctype, the real one for every other."""
	real = frappe.get_meta
	return patch.object(
		frappe,
		"get_meta",
		side_effect=lambda dt, *args, **kw: meta if dt == doctype else real(dt, *args, **kw),
	)


class TestUTSTab(IntegrationTestCase):
	def test_every_form_has_its_uts_fields_in_the_tab(self):
		for doctype in CUSTOM_FIELDS:
			with self.subTest(doctype=doctype):
				self.assertEqual(_tabs(_fields(_meta(doctype)))["uts_tab"], _block(doctype))

	def test_the_tab_is_always_shown_and_hangs_on_a_standard_field(self):
		for doctype, fields in CUSTOM_FIELDS.items():
			with self.subTest(doctype=doctype):
				self.assertEqual((fields[0]["fieldname"], fields[0]["fieldtype"]), ("uts_tab", "Tab Break"))
				self.assertNotIn("depends_on", fields[0])
				self.assertIn(fields[0]["insert_after"], _standard_order(doctype))

	def test_no_other_tab_loses_a_field(self):
		"""The new tab ends the one before it instead of cutting it in two."""
		for doctype in CUSTOM_FIELDS:
			with self.subTest(doctype=doctype):
				fields = _fields(_meta(doctype))
				standard = set(_standard_order(doctype))
				without = [field for field in fields if field[0] in standard]
				expected = _tabs(without)
				actual = {tab: [f for f in names if f in standard] for tab, names in _tabs(fields).items()}
				self.assertEqual({tab: names for tab, names in actual.items() if names}, expected)

	def test_an_order_saved_with_the_old_section_is_put_right(self):
		"""The old fields stay where the saved order has them, the new tab empty; the block goes to the tab."""
		for doctype in CUSTOM_FIELDS:
			with self.subTest(doctype=doctype):
				block = _block(doctype)
				names = [name for name, _ in _fields(_meta(doctype)) if name not in block]
				saved = [*names[:2], "uts_section", *block[1:], *names[2:]]
				fields = _fields(_meta(doctype, saved))
				self.assertEqual(layout.outside_tab(fields, block), block[1:])
				order = layout.full_order(fields, block, CUSTOM_FIELDS[doctype][0]["insert_after"])
				repaired = _fields(_meta(doctype, order))
				self.assertEqual([name for name, _ in repaired], order)
				self.assertEqual(_tabs(repaired)["uts_tab"], block)
				self.assertEqual([name for name in order if name not in block], names)

	def test_the_repaired_order_is_saved_and_a_right_form_is_left_alone(self):
		doctype = "Item"
		setter = {"doc_type": doctype, "property": "field_order", "doctype_or_field": "DocType"}
		block = _block(doctype)
		names = [name for name, _ in _fields(_meta(doctype)) if name not in block]
		broken = _meta(doctype, [*names[:2], *block[1:], *names[2:]])
		frappe.db.delete("Property Setter", setter)
		only_item = patch.dict(layout.CUSTOM_FIELDS, {doctype: CUSTOM_FIELDS[doctype]}, clear=True)
		with only_item, _form_is(doctype, _meta(doctype)):
			layout.keep_uts_fields_in_tab()
		self.assertFalse(frappe.db.exists("Property Setter", setter))
		with only_item, _form_is(doctype, broken):
			layout.keep_uts_fields_in_tab()
		saved = json.loads(frappe.db.get_value("Property Setter", setter, "value"))
		self.assertEqual(_tabs(_fields(_meta(doctype, saved)))["uts_tab"], block)

	def test_the_old_sections_are_removed(self):
		for doctype in CUSTOM_FIELDS:
			self.assertIn(f"{doctype}-uts_section", OBSOLETE_CUSTOM_FIELDS)
			self.assertNotIn("uts_section", _block(doctype))
