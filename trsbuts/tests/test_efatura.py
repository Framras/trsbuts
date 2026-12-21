"""The medical device IDs of an e-Fatura row (trebelge's hook) – with a fake repository."""

from unittest.mock import patch

import frappe
from frappe.tests import UnitTestCase

from trsbuts import efatura, hooks
from trsbuts.UTSRepository import ItemInfo

UNO = "8680222690047"
LOT = {"lno": "0714450", "manufacturing_date": "2025-02-18"}


class FakeRepo:
	def __init__(self, tracked=True, batch=LOT, entries=()):
		self._tracked, self._batch, self._entries = tracked, batch, list(entries)

	def item_info(self, item_code):
		return ItemInfo(item_code, self._tracked, UNO, False, None, None)

	def bundle_entries(self, bundle):
		return self._entries

	def batch(self, batch_no):
		return self._batch

	def lot_number(self, batch_no):
		return self._batch.get("lno")

	def serial_batch(self, serial_no):
		return None

	def serial_dates(self, serial_no):
		return {}


def _row(**values):
	return frappe._dict(name="r1", item_code="I", qty=2, stock_qty=2, **values)


class TestLineIds(UnitTestCase):
	def _ids(self, row, **repo):
		with patch("trsbuts.UTSDocumentAdapter.AbstractDocumentAdapter.UTSRepository", lambda: FakeRepo(**repo)):
			return efatura.line_ids(row)

	def test_trebelge_calls_it(self):
		self.assertIs(frappe.get_attr(hooks.trebelge_medicine_line_ids), efatura.line_ids)

	def test_one_id_per_serial(self):
		entries = [{"serial_no": s, "batch_no": "B1", "qty": 1} for s in ("S1", "S2")]
		self.assertEqual(
			self._ids(_row(serial_and_batch_bundle="SBB"), entries=entries),
			[(f"(UNO){UNO}(LNO)0714450(SNO){s}(URT)250218", "TIBBICIHAZ") for s in ("S1", "S2")],
		)

	def test_a_lot_is_written_once_without_serial(self):
		entries = [{"serial_no": None, "batch_no": "B1", "qty": 1}] * 2
		self.assertEqual(
			self._ids(_row(serial_and_batch_bundle="SBB"), entries=entries),
			[(f"(UNO){UNO}(LNO)0714450(URT)250218", "TIBBICIHAZ")],
		)

	def test_lot_of_the_delivery_note_row(self):
		with patch.object(efatura.frappe, "get_doc", return_value=_row(batch_no="B1")) as get_doc:
			found = self._ids(_row(dn_detail="dn1"))
		get_doc.assert_called_once_with("Delivery Note Item", "dn1")
		self.assertEqual(found, [(f"(UNO){UNO}(LNO)0714450(URT)250218", "TIBBICIHAZ")])

	def test_typed_ids_are_written_as_they_are(self):
		self.assertEqual(self._ids(_row(uts_ids=" (UNO)1(LNO)2(URT)250101\n\n")), [("(UNO)1(LNO)2(URT)250101", "TIBBICIHAZ")])

	def test_untracked_item_is_not_ours(self):
		self.assertIsNone(self._ids(_row(batch_no="B1"), tracked=False))
		self.assertIsNone(self._ids(frappe._dict(name="r1")))

	def test_missing_part_gives_no_id(self):
		self.assertEqual(self._ids(_row()), [])  # no lot
		self.assertEqual(self._ids(_row(batch_no="B1"), batch={"lno": "0714450"}), [])  # no production date
