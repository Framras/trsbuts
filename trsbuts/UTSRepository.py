"""Repository pattern: every database read the integration needs lives here, so strategies, handlers and
adapters stay free of query code (and can be tested with a fake repository)."""

from dataclasses import dataclass

import frappe
from frappe.utils import cint

from trsbuts.constants import (
	COMPANY_SETTINGS_DOCTYPE,
	COUNTRY_DOCTYPE,
	MOVEMENT_DOCTYPE,
	MOVEMENT_ITEM_DOCTYPE,
	PENDING_INCOMING_DOCTYPE,
	PRODUCT_NUMBER_BARCODE_TYPES,
	SETTINGS_DOCTYPE,
	RowStatus,
)


@dataclass(frozen=True)
class ItemInfo:
	item_code: str
	tracked: bool
	product_number: str | None
	system_pack: bool
	manufacturer_no: int | None
	origin_country: str | None  # ÜTS country code, e.g. "038"


@dataclass(frozen=True)
class CompanyProfile:
	company: str
	institution_no: int | None
	use_test: bool
	automation: bool
	manufacturer: bool
	importer: bool
	distributor: bool
	service_provider: bool
	healthcare_provider: bool
	sales_point: bool


class UTSRepository:
	# -- settings ------------------------------------------------------------------------------------
	def integration_enabled(self) -> bool:
		return bool(cint(frappe.db.get_single_value(SETTINGS_DOCTYPE, "enable")))

	def integration_settings(self):
		return frappe.get_cached_doc(SETTINGS_DOCTYPE)

	def company_profile(self, company: str) -> CompanyProfile | None:
		if not company or not frappe.db.exists(COMPANY_SETTINGS_DOCTYPE, company):
			return None
		s = frappe.get_cached_doc(COMPANY_SETTINGS_DOCTYPE, company)
		return CompanyProfile(
			company=company,
			institution_no=cint(s.get("uts_institution_no")) or None,
			use_test=bool(cint(s.get("usetest"))),
			automation=bool(cint(s.get("automation"))),
			manufacturer=bool(cint(s.get("role_manufacturer"))),
			importer=bool(cint(s.get("role_importer"))),
			distributor=bool(cint(s.get("role_distributor"))),
			service_provider=bool(cint(s.get("role_service_provider"))),
			healthcare_provider=bool(cint(s.get("role_healthcare_provider"))),
			sales_point=bool(cint(s.get("role_sales_point"))),
		)

	def automated_companies(self) -> list[str]:
		return frappe.get_all(COMPANY_SETTINGS_DOCTYPE, filters={"automation": 1}, pluck="name")

	# -- items, batches, serials ---------------------------------------------------------------------
	def item_info(self, item_code: str) -> ItemInfo:
		cache = frappe.local.__dict__.setdefault("trsbuts_item_cache", {})
		if item_code in cache:
			return cache[item_code]
		item = frappe.db.get_value(
			"Item",
			item_code,
			[
				"name",
				"uts_tracked",
				"uts_product_number",
				"uts_system_pack",
				"uts_manufacturer_no",
				"country_of_origin",
			],
			as_dict=True,
		)
		if not item:
			info = ItemInfo(item_code, False, None, False, None, None)
		else:
			info = ItemInfo(
				item_code=item_code,
				tracked=bool(cint(item.uts_tracked)),
				product_number=(item.uts_product_number or "").strip() or self._barcode(item_code),
				system_pack=bool(cint(item.uts_system_pack)),
				manufacturer_no=cint(item.uts_manufacturer_no) or None,
				origin_country=self.uts_country_code(item.country_of_origin),
			)
		cache[item_code] = info
		return info

	def _barcode(self, item_code: str) -> str | None:
		rows = frappe.get_all(
			"Item Barcode",
			filters={"parent": item_code, "parenttype": "Item"},
			fields=["barcode", "barcode_type"],
			order_by="idx asc",
		)
		for preferred in PRODUCT_NUMBER_BARCODE_TYPES:
			for row in rows:
				if (row.barcode_type or "").upper() == preferred:
					return row.barcode.strip()
		return None

	def batch(self, batch_no: str | None) -> dict:
		if not batch_no:
			return {}
		return (
			frappe.db.get_value(
				"Batch",
				batch_no,
				["name", "batch_id", "vendor_batch", "manufacturing_date", "expiry_date"],
				as_dict=True,
			)
			or {}
		)

	def lot_number(self, batch_no: str | None) -> str | None:
		"""ÜTS lot number: the manufacturer's lot (Batch.vendor_batch) when given, else the batch id."""
		b = self.batch(batch_no)
		return ((b.get("vendor_batch") or "").strip() or b.get("batch_id")) if b else None

	def serial_dates(self, serial_no: str | None) -> dict:
		"""Production/expiry dates of a serial tracked unit without a batch (custom fields on Serial No)."""
		if not serial_no:
			return {}
		return (
			frappe.db.get_value(
				"Serial No", serial_no, ["uts_manufacturing_date", "uts_expiry_date"], as_dict=True
			)
			or {}
		)

	def serial_batch(self, serial_no: str | None) -> str | None:
		return frappe.db.get_value("Serial No", serial_no, "batch_no") if serial_no else None

	def bundle_entries(self, bundle: str | None) -> list:
		if not bundle:
			return []
		return frappe.get_all(
			"Serial and Batch Entry",
			filters={"parent": bundle, "parenttype": "Serial and Batch Bundle"},
			fields=["serial_no", "batch_no", "qty"],
			order_by="idx asc",
		)

	# -- countries -----------------------------------------------------------------------------------
	def uts_country_code(self, country: str | None) -> str | None:
		if not country:
			return None
		return frappe.db.get_value("Country", country, "uts_country") or frappe.db.get_value(
			COUNTRY_DOCTYPE, {"country": country}, "name"
		)

	def address_country(self, address: str | None) -> str | None:
		return frappe.db.get_value("Address", address, "country") if address else None

	# -- parties -------------------------------------------------------------------------------------
	def party(self, party_type: str, party: str) -> dict:
		fields = ["name", "tax_id", "uts_institution_no", "uts_party_profile"]
		fields.append("customer_type" if party_type == "Customer" else "supplier_type")
		fields.append("customer_primary_address" if party_type == "Customer" else "supplier_primary_address")
		row = frappe.db.get_value(party_type, party, fields, as_dict=True) or {}
		if party_type == "Supplier":
			row["country"] = frappe.db.get_value("Supplier", party, "country")
		return row

	# -- movements -----------------------------------------------------------------------------------
	def movements_for(self, reference_doctype: str, reference_name: str, docstatus: int = 1) -> list[str]:
		return frappe.get_all(
			MOVEMENT_DOCTYPE,
			filters={
				"reference_doctype": reference_doctype,
				"reference_name": reference_name,
				"docstatus": docstatus,
			},
			pluck="name",
			order_by="creation asc",
		)

	def original_rows(self, reference_doctype: str, reference_name: str) -> list:
		"""Sent rows of the movements created for a document (used to answer returns)."""
		names = self.movements_for(reference_doctype, reference_name)
		if not names:
			return []
		return frappe.get_all(
			MOVEMENT_ITEM_DOCTYPE,
			PENDING_INCOMING_DOCTYPE,
			filters={"parent": ("in", names), "status": RowStatus.SENT},
			fields=["parent", "item_code", "batch_no", "serial_no", "uts_bid", "adt"],
			order_by="idx asc",
		)

	def pending_incoming_bid(self, kind: str, sender_no, uno, lno=None, sno=None) -> str | None:
		"""Notification id (VBI/GVI) of a transfer made to us, from the synced pending incoming list."""
		if not uno:
			return None
		filters = {"uno": uno, "notification_kind": kind}
		if sender_no:
			filters["gkk"] = str(sender_no)
		if sno:
			filters["sno"] = sno
		elif lno:
			filters["lno"] = lno
		return frappe.db.get_value(PENDING_INCOMING_DOCTYPE, filters, "bid", order_by="creation desc")

	def movement_type(self, movement: str) -> str | None:
		return frappe.db.get_value(MOVEMENT_DOCTYPE, movement, "movement_type")
