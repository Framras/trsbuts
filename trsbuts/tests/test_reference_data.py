"""Reference data and doctype definitions stay in sync with constants."""

import json
import os

from frappe.tests import UnitTestCase

from trsbuts.constants import (
	STOCK_ENTRY_MOVEMENT_TYPES,
	MovementStatus,
	MovementType,
	PartyProfile,
	RowStatus,
)
from trsbuts.custom_fields import CUSTOM_FIELDS

APP = os.path.dirname(os.path.dirname(__file__))


def _doctype(name):
	scrub = name.lower().replace(" ", "_")
	with open(os.path.join(APP, "trsbuts", "doctype", scrub, scrub + ".json"), encoding="utf-8") as fh:
		return json.load(fh)


def _options(doctype, field):
	return [
		o
		for o in next(f for f in _doctype(doctype)["fields"] if f["fieldname"] == field)["options"].split(
			"\n"
		)
		if o
	]


class TestReferenceData(UnitTestCase):
	def test_countries(self):
		with open(os.path.join(APP, "data", "tr_uts_country.json"), encoding="utf-8") as fh:
			rows = json.load(fh)
		self.assertEqual(len(rows), 242)
		codes = [r["code"] for r in rows]
		self.assertEqual(len(set(codes)), 242)
		self.assertTrue(all(len(c) == 3 and c.isdigit() for c in codes))
		by_code = {r["code"]: r for r in rows}
		self.assertEqual(by_code["052"]["country"], "Türkiye")
		self.assertEqual(by_code["038"]["country"], "Austria")
		self.assertEqual(by_code["004"]["country"], "Germany")
		self.assertIsNone(by_code["601"]["country"])  # Kuzey Kıbrıs TC has no ERPNext country

	def test_select_options_match_constants(self):
		self.assertEqual(_options("TR UTS Movement", "movement_type"), MovementType.all())
		self.assertEqual(
			set(_options("TR UTS Movement", "status")),
			{v for k, v in vars(MovementStatus).items() if k.isupper()},
		)
		self.assertEqual(
			set(_options("TR UTS Movement Item", "status")),
			{v for k, v in vars(RowStatus).items() if k.isupper()},
		)
		party = next(f for f in CUSTOM_FIELDS["Customer"] if f["fieldname"] == "uts_party_profile")
		self.assertEqual([o for o in party["options"].split("\n") if o], PartyProfile.all())
		se = next(f for f in CUSTOM_FIELDS["Stock Entry"] if f["fieldname"] == "uts_movement_type")
		self.assertTrue(set(o for o in se["options"].split("\n") if o) <= set(MovementType.all()))
		self.assertEqual(len(STOCK_ENTRY_MOVEMENT_TYPES), len(set(STOCK_ENTRY_MOVEMENT_TYPES)))

	def test_custom_fields_have_unique_names(self):
		for doctype, fields in CUSTOM_FIELDS.items():
			names = [f["fieldname"] for f in fields]
			self.assertEqual(len(names), len(set(names)), doctype)
