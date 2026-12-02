"""End-to-end on a site: ERPNext documents → TR UTS Movement → ÜTS requests (HTTP replaced by a fake)."""

import json
import random
from unittest.mock import patch

import frappe
from frappe.tests import IntegrationTestCase
from frappe.utils import add_days, today

from trsbuts.constants import COMPANY_SETTINGS_DOCTYPE, MOVEMENT_DOCTYPE, SETTINGS_DOCTYPE, MovementType
from trsbuts.request_cache import clear_request_cache

COMPANY = "_UTS Test Company"
ABBR = "_UTC"
ITEM = "_UTS Test Lot Device"
SUPPLIER = "_UTS Foreign Supplier"
CUSTOMER = "_UTS Hospital"
UNO = "8690000000017"


class FakeUTS:
	"""Stands in for HttpTransport.post: records every call, answers with a notification id or an error."""

	def __init__(self):
		self.calls: list[tuple[str, dict]] = []
		self.fail_paths: set[str] = set()
		self.answers: dict[str, dict] = {}

	def post(self, url, headers, payload):
		path = url.split(".gov.tr", 1)[-1]
		self.calls.append((path, payload))
		if any(path.endswith(p) for p in self.fail_paths):
			return 200, json.dumps({"MSJ": [{"TIP": "HATA", "MET": "Test hatası", "KOD": "UTS-H999"}]})
		for suffix, body in self.answers.items():
			if path.endswith(suffix):
				return 200, json.dumps(body)
		return 200, json.dumps({"SNC": f"bid-{len(self.calls)}", "MSJ": []})

	def paths(self):
		return [p for p, _ in self.calls]


def _leaf(doctype):
	"""First non-group record of a tree doctype (item/customer/supplier group, territory)."""
	return frappe.db.get_value(doctype, {"is_group": 0}, "name", order_by="lft asc")


def _ensure(doctype, name, values):
	if frappe.db.exists(doctype, name):
		return frappe.get_doc(doctype, name)
	doc = frappe.get_doc({"doctype": doctype, **values})
	doc.insert(ignore_permissions=True)
	return doc


class TestERPNextFlow(IntegrationTestCase):
	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		frappe.db.set_single_value("Stock Settings", "enable_serial_and_batch_no_for_item", 1)
		year = today()[:4]
		if not frappe.db.exists("Fiscal Year", year):
			frappe.get_doc(
				{
					"doctype": "Fiscal Year",
					"year": year,
					"year_start_date": f"{year}-01-01",
					"year_end_date": f"{year}-12-31",
				}
			).insert(ignore_permissions=True)
		_ensure(
			"Company",
			COMPANY,
			{
				"company_name": COMPANY,
				"abbr": ABBR,
				"country": "Türkiye",
				"default_currency": "TRY",
				"tax_id": "1234567890",
				"chart_of_accounts": "Standard",
			},
		)
		_ensure(
			"Item",
			ITEM,
			{
				"item_code": ITEM,
				"item_group": _leaf("Item Group"),
				"stock_uom": "Nos",
				"is_stock_item": 1,
				"has_batch_no": 1,
				"uts_tracked": 1,
				"uts_product_number": UNO,
				"country_of_origin": "Austria",
				"valuation_rate": 10,
			},
		)
		_ensure(
			"Supplier",
			SUPPLIER,
			{"supplier_name": SUPPLIER, "supplier_group": _leaf("Supplier Group"), "country": "Germany"},
		)
		_ensure(
			"Customer",
			CUSTOMER,
			{
				"customer_name": CUSTOMER,
				"customer_group": _leaf("Customer Group"),
				"territory": _leaf("Territory"),
				"customer_type": "Company",
				"uts_institution_no": "77",
			},
		)
		settings = frappe.get_single(SETTINGS_DOCTYPE)
		settings.enable = 1
		settings.send_mode = "Anında"
		settings.stop_on_error = 1
		settings.log_requests = 0
		settings.save(ignore_permissions=True)
		if not frappe.db.exists(COMPANY_SETTINGS_DOCTYPE, COMPANY):
			frappe.get_doc(
				{
					"doctype": COMPANY_SETTINGS_DOCTYPE,
					"company_name": COMPANY,
					"automation": 1,
					"role_importer": 1,
					"role_distributor": 1,
					"uts_institution_no": 99,
					"systemtoken": "test-token",
				}
			).insert(ignore_permissions=True)
		frappe.clear_cache()

	def setUp(self):
		self.fake = FakeUTS()
		self.patcher = patch(
			"trsbuts.UTSTransport.HttpTransport.HttpTransport.post", side_effect=self.fake.post
		)
		self.patcher.start()
		clear_request_cache("trsbuts_connections", "trsbuts_item_cache")
		self.batch = frappe.get_doc(
			{
				"doctype": "Batch",
				"item": ITEM,
				"batch_id": frappe.generate_hash(length=8),
				"vendor_batch": "LOT-" + frappe.generate_hash(length=4),
				"manufacturing_date": add_days(today(), -30),
				"expiry_date": add_days(today(), 700),
			}
		).insert(ignore_permissions=True)

	def tearDown(self):
		self.patcher.stop()

	def _receipt(self, qty=10):
		pr = frappe.get_doc(
			{
				"doctype": "Purchase Receipt",
				"company": COMPANY,
				"supplier": SUPPLIER,
				"posting_date": today(),
				"irsaliye_tarihi": today(),  # mandatory field added by trtaxoffices
				"uts_customs_declaration_no": "26340100IM000001",
				"items": [
					{
						"item_code": ITEM,
						"qty": qty,
						"rate": 10,
						"warehouse": f"Stores - {ABBR}",
						"use_serial_batch_fields": 1,
						"batch_no": self.batch.name,
					}
				],
			}
		)
		pr.insert(ignore_permissions=True)
		pr.submit()
		return pr

	def _delivery(self, qty=4):
		dn = frappe.get_doc(
			{
				"doctype": "Delivery Note",
				"company": COMPANY,
				"customer": CUSTOMER,
				"posting_date": today(),
				"items": [
					{
						"item_code": ITEM,
						"qty": qty,
						"rate": 20,
						"warehouse": f"Stores - {ABBR}",
						"use_serial_batch_fields": 1,
						"batch_no": self.batch.name,
					}
				],
			}
		)
		dn.insert(ignore_permissions=True)
		dn.submit()
		return dn

	def _movement(self, doctype, name):
		names = frappe.get_all(
			MOVEMENT_DOCTYPE, filters={"reference_doctype": doctype, "reference_name": name}, pluck="name"
		)
		self.assertEqual(len(names), 1, names)
		return frappe.get_doc(MOVEMENT_DOCTYPE, names[0])

	def test_purchase_receipt_from_foreign_supplier_is_import(self):
		pr = self._receipt()
		movement = self._movement("Purchase Receipt", pr.name)
		self.assertEqual(movement.movement_type, MovementType.ITHALAT)
		self.assertEqual(movement.status, "Gönderildi")
		path, payload = self.fake.calls[-1]
		self.assertEqual(path, "/UTS/uh/rest/bildirim/ithalat/ekle")
		self.assertEqual(payload["UNO"], UNO)
		self.assertEqual(payload["LNO"], self.batch.vendor_batch)
		self.assertEqual(payload["ADT"], 10)
		self.assertEqual(payload["IEU"], "004")  # supplier country Germany
		self.assertEqual(payload["MEU"], "038")  # item origin Austria
		self.assertEqual(payload["GBN"], "26340100IM000001")
		self.assertEqual(payload["URT"], str(self.batch.manufacturing_date))
		self.assertEqual(movement.items[0].uts_bid, f"bid-{len(self.fake.calls)}")

	def test_delivery_to_registered_customer_then_cancel(self):
		self._receipt()
		dn = self._delivery(qty=4)
		movement = self._movement("Delivery Note", dn.name)
		self.assertEqual(movement.movement_type, MovementType.VERME)
		path, payload = self.fake.calls[-1]
		self.assertEqual(path, "/UTS/uh/rest/bildirim/verme/ekle")
		self.assertEqual((payload["KUN"], payload["BNO"], payload["ADT"]), (77, dn.name, 4))
		bid = movement.items[0].uts_bid

		dn.reload()
		dn.cancel()
		self.assertEqual(self.fake.calls[-1], ("/UTS/uh/rest/bildirim/verme/iptal", {"BID": bid}))
		movement.reload()
		self.assertEqual(movement.docstatus, 2)
		self.assertEqual(movement.items[0].status, "İptal Edildi")

	def test_refused_cancel_blocks_erpnext_cancel(self):
		self._receipt()
		dn = self._delivery(qty=2)
		self.fake.fail_paths.add("/verme/iptal")
		dn.reload()
		with self.assertRaises(frappe.ValidationError):
			dn.cancel()
		self.assertEqual(frappe.db.get_value("Delivery Note", dn.name, "docstatus"), 1)

	def test_uts_error_stops_submit_in_immediate_mode(self):
		self.fake.fail_paths.add("/ithalat/ekle")
		with self.assertRaisesRegex(frappe.ValidationError, "Test hatası"):
			self._receipt()
		self.assertEqual(self.fake.paths()[-1], "/UTS/uh/rest/bildirim/ithalat/ekle")

	def test_sales_return_is_receipt_from_customer(self):
		self._receipt()
		dn = self._delivery(qty=4)
		from erpnext.stock.doctype.delivery_note.delivery_note import make_sales_return

		ret = make_sales_return(dn.name)
		ret.items[0].qty = -1
		ret.items[0].use_serial_batch_fields = 1
		ret.items[0].batch_no = self.batch.name
		ret.items[0].serial_and_batch_bundle = None
		ret.insert(ignore_permissions=True)
		ret.submit()
		movement = self._movement("Delivery Note", ret.name)
		self.assertEqual(movement.movement_type, MovementType.ALMA)
		path, payload = self.fake.calls[-1]
		self.assertEqual(path, "/UTS/uh/rest/bildirim/alma/ekle")
		self.assertEqual(
			(payload["GKK"], payload["UNO"], payload["LNO"], payload["ADT"]),
			(77, UNO, self.batch.vendor_batch, 1),
		)

	def test_export_needs_customs_declaration(self):
		self._receipt()
		customer = _ensure(
			"Customer",
			"_UTS Foreign Customer",
			{
				"customer_name": "_UTS Foreign Customer",
				"customer_group": _leaf("Customer Group"),
				"territory": _leaf("Territory"),
				"customer_type": "Company",
				"uts_party_profile": "Yurt Dışı",
			},
		)
		dn = frappe.get_doc(
			{
				"doctype": "Delivery Note",
				"company": COMPANY,
				"customer": customer.name,
				"items": [
					{
						"item_code": ITEM,
						"qty": 1,
						"rate": 20,
						"warehouse": f"Stores - {ABBR}",
						"use_serial_batch_fields": 1,
						"batch_no": self.batch.name,
					}
				],
			}
		)
		dn.insert(ignore_permissions=True)
		with self.assertRaisesRegex(frappe.ValidationError, "GBN"):
			dn.submit()
		dn.reload()
		self.assertEqual(dn.docstatus, 0)  # stopped in validate, before anything was posted
		dn.uts_customs_declaration_no = "26340100EX000001"
		dn.submit()
		self.assertEqual(self.fake.calls[-1][0], "/UTS/uh/rest/bildirim/ihracat/ekle")
		self.assertEqual(self.fake.calls[-1][1]["GBN"], "26340100EX000001")

	def test_stock_entry_waste(self):
		self._receipt()
		se = frappe.get_doc(
			{
				"doctype": "Stock Entry",
				"company": COMPANY,
				"purpose": "Material Issue",
				"stock_entry_type": "Material Issue",
				"uts_movement_type": MovementType.HEK_ZAYIAT,
				"uts_hek_type": "YANGIN",
				"items": [
					{
						"item_code": ITEM,
						"qty": 1,
						"s_warehouse": f"Stores - {ABBR}",
						"use_serial_batch_fields": 1,
						"batch_no": self.batch.name,
					}
				],
			}
		)
		se.insert(ignore_permissions=True)
		se.submit()
		path, payload = self.fake.calls[-1]
		self.assertEqual(path, "/UTS/uh/rest/bildirim/hekZayiat/ekle")
		self.assertEqual(payload["TUR"], "YANGIN")
		self.assertEqual(payload["ADT"], 1)

	def test_untracked_or_skipped_documents_send_nothing(self):
		before = len(self.fake.calls)
		pr = frappe.get_doc(
			{
				"doctype": "Purchase Receipt",
				"company": COMPANY,
				"supplier": SUPPLIER,
				"uts_skip": 1,
				"irsaliye_tarihi": today(),
				"items": [
					{
						"item_code": ITEM,
						"qty": 1,
						"rate": 10,
						"warehouse": f"Stores - {ABBR}",
						"use_serial_batch_fields": 1,
						"batch_no": self.batch.name,
					}
				],
			}
		)
		pr.insert(ignore_permissions=True)
		pr.submit()
		self.assertEqual(len(self.fake.calls), before)

	def test_background_mode_queues_then_sends(self):
		from trsbuts.trsbuts.doctype.tr_uts_movement.tr_uts_movement import send_movement

		frappe.db.set_single_value(SETTINGS_DOCTYPE, "send_mode", "Arka Planda")
		frappe.clear_document_cache(SETTINGS_DOCTYPE, SETTINGS_DOCTYPE)
		try:
			with patch("frappe.enqueue") as enqueue:
				pr = self._receipt()
			movement = self._movement("Purchase Receipt", pr.name)
			self.assertEqual(movement.status, "Kuyrukta")
			self.assertFalse(self.fake.calls)
			self.assertEqual(enqueue.call_args.kwargs["name"], movement.name)
			send_movement(movement.name)  # what the worker runs
			movement.reload()
			self.assertEqual(movement.status, "Gönderildi")
			self.assertEqual(self.fake.paths(), ["/UTS/uh/rest/bildirim/ithalat/ekle"])
		finally:
			frappe.db.set_single_value(SETTINGS_DOCTYPE, "send_mode", "Anında")
			frappe.clear_document_cache(SETTINGS_DOCTYPE, SETTINGS_DOCTYPE)

	def test_pending_incoming_sync_feeds_receipt_vbi(self):
		from trsbuts.api import sync_pending_incoming

		supplier = _ensure(
			"Supplier",
			"_UTS Domestic Distributor",
			{
				"supplier_name": "_UTS Domestic Distributor",
				"supplier_group": _leaf("Supplier Group"),
				"country": "Türkiye",
				"uts_institution_no": "55",
			},
		)
		self.fake.answers["/bildirim/alma/bekleyenler/sorgula/offset"] = {
			"SNC": {
				"LST": [
					{
						"GKK": 55,
						"UNO": UNO,
						"LNO": self.batch.vendor_batch,
						"ADT": 3,
						"BID": "vbi-" + self.batch.name,
						"BNO": "IRS-55",
					}
				]
			}
		}
		self.fake.answers["/bildirim/geriCekmeAlma/bekleyenler/offset"] = {"SNC": {"LST": []}}
		self.assertEqual(sync_pending_incoming(company=COMPANY), 1)
		pr = frappe.get_doc(
			{
				"doctype": "Purchase Receipt",
				"company": COMPANY,
				"supplier": supplier.name,
				"irsaliye_tarihi": today(),
				"items": [
					{
						"item_code": ITEM,
						"qty": 3,
						"rate": 10,
						"warehouse": f"Stores - {ABBR}",
						"use_serial_batch_fields": 1,
						"batch_no": self.batch.name,
					}
				],
			}
		)
		pr.insert(ignore_permissions=True)
		pr.submit()
		path, payload = self.fake.calls[-1]
		self.assertEqual(path, "/UTS/uh/rest/bildirim/alma/ekle")
		self.assertEqual(payload["VBI"], "vbi-" + self.batch.name)
		self.assertEqual(payload["GKK"], 55)

	def test_service_contract_provision_and_end(self):
		from trsbuts.trsbuts.doctype.tr_uts_service_contract.tr_uts_service_contract import (
			end_service_provision,
			notify_service_provision,
		)

		item = _ensure(
			"Item",
			"_UTS Test Serial Device",
			{
				"item_code": "_UTS Test Serial Device",
				"item_group": _leaf("Item Group"),
				"stock_uom": "Nos",
				"is_stock_item": 1,
				"has_serial_no": 1,
				"uts_tracked": 1,
				"uts_product_number": "8690000000024",
			},
		)
		serial = frappe.get_doc(
			{
				"doctype": "Serial No",
				"serial_no": "SN-" + frappe.generate_hash(length=6),
				"item_code": item.name,
			}
		).insert(ignore_permissions=True)
		contract = frappe.get_doc(
			{
				"doctype": "TR UTS Service Contract",
				"company": COMPANY,
				"customer": CUSTOMER,
				"hospital_institution_no": 77,
				"contract_name": "Görüntüleme",
				"contract_no": str(random.randint(100000, 999999)),
				"start_date": add_days(today(), -1),
				"end_date": add_days(today(), 365),
				"equipment": [{"item_code": item.name, "serial_no": serial.name}],
			}
		).insert(ignore_permissions=True)
		notify_service_provision(contract.name)
		path, payload = self.fake.calls[-1]
		self.assertEqual(path, "/UTS/uh/rest/bildirim/hizmetSunum/ekle")
		self.assertEqual(
			payload,
			{
				"UNO": "8690000000024",
				"SNO": serial.name,
				"GIT": today(),
				"KUN": 77,
				"BNO": int(contract.contract_no),
			},
		)
		contract.reload()
		self.assertEqual(contract.equipment[0].status, "Hizmette")
		end_service_provision(contract.name, contract.equipment[0].name)
		self.assertEqual(self.fake.calls[-1][0], "/UTS/uh/rest/bildirim/hizmetSunum/sonlandir")
		contract.reload()
		self.assertEqual(contract.equipment[0].status, "Sonlandırıldı")
