import json

from frappe.utils import cint, getdate


def _date(value) -> str | None:
	"""ÜTS dates are YYYY-AA-GG."""
	if not value:
		return None
	return getdate(value).strftime("%Y-%m-%d")


def _int(value) -> int | None:
	value = cint(value)
	return value or None


def _text(value) -> str | None:
	value = str(value).strip() if value is not None else ""
	return value or None


def _get(obj, field):
	if obj is None:
		return None
	if isinstance(obj, dict):
		return obj.get(field)
	return getattr(obj, field, None)


class UTSPayloadBuilder:
	"""Collects every value a movement row can provide, keyed by ÜTS JSON codes.

	Keys starting with "_" are internal (used by specifications) and are never sent.
	The strategy finally keeps only the codes its service accepts.
	"""

	def __init__(self):
		self._payload: dict = {}

	def reset(self) -> "UTSPayloadBuilder":
		self._payload = {}
		return self

	def _put(self, code: str, value) -> None:
		if value not in (None, "", [], {}):
			self._payload[code] = value

	# -- steps --------------------------------------------------------------------------------------
	def set_product(self, row) -> "UTSPayloadBuilder":
		self._put("UNO", _text(_get(row, "uno")))
		self._put("LNO", _text(_get(row, "lno")))
		self._put("SNO", _text(_get(row, "sno")))
		self._put("UDI", _text(_get(row, "udi")))
		if not _text(_get(row, "sno")):
			self._put("ADT", _int(_get(row, "adt")))
		self._put("URT", _date(_get(row, "urt")))
		self._put("SKT", _date(_get(row, "skt")))
		self._put("_EXPIRY", _date(_get(row, "skt")))
		self._put("MEU", _text(_get(row, "origin_country")))
		return self

	def set_quantity_for_udi(self, row) -> "UTSPayloadBuilder":
		"""Eşsiz kimlik services take ADT even for serial items (default 1)."""
		self._put("ADT", _int(_get(row, "adt")) or 1)
		return self

	def set_sub_products(self, row, code: str) -> "UTSPayloadBuilder":
		"""SIP (sistem/işlem paketi) or KUS (kozmetik ürün seti) list of sub products."""
		raw = _get(row, "sub_products")
		if raw:
			items = json.loads(raw) if isinstance(raw, str) else raw
			self._put(code, [{k: v for k, v in i.items() if v not in (None, "")} for i in items])
		return self

	def set_counterparty(self, movement, institution_code: str | None) -> "UTSPayloadBuilder":
		if institution_code:
			self._put(institution_code, _int(_get(movement, "institution_no")))
		self._put("VKN", _int(_get(movement, "tax_id")))
		self._put("UIK", _int(_get(movement, "manufacturer_institution_no")))
		self._put("TYK", _int(_get(movement, "consumption_institution_no")))
		self._put("HSK", _int(_get(movement, "service_institution_no")))
		return self

	def set_document(self, movement) -> "UTSPayloadBuilder":
		self._put("BNO", _text(_get(movement, "document_no")))
		self._put("GBN", _text(_get(movement, "customs_declaration_no")))
		self._put("IEU", _text(_get(movement, "import_country")))
		self._put("ITT", _date(_get(movement, "import_date")))
		self._put("GIT", _date(_get(movement, "posting_date")))
		if _get(movement, "free_sample") is not None:
			self._put("BEN", "EVET" if cint(_get(movement, "free_sample")) else "HAYIR")
		return self

	def set_reference(self, row, reference_code: str | None) -> "UTSPayloadBuilder":
		"""VBI / GVI / GKI / UTI / TID: the earlier notification this one answers."""
		if reference_code:
			self._put(reference_code, _text(_get(row, "ref_bid")))
		return self

	def set_reason(self, movement) -> "UTSPayloadBuilder":
		self._put("GRK", _text(_get(movement, "reason")))
		self._put("DGA", _text(_get(movement, "other_reason")))
		return self

	def set_hek_type(self, movement) -> "UTSPayloadBuilder":
		self._put("TUR", _text(_get(movement, "hek_type")))
		self._put("DTA", _text(_get(movement, "other_description")))
		return self

	def set_person(self, movement, name_codes: tuple[str, str]) -> "UTSPayloadBuilder":
		first, last = name_codes
		self._put(first, _text(_get(movement, "first_name")))
		self._put(last, _text(_get(movement, "last_name")))
		self._put("TKN", _int(_get(movement, "tc_identity_no")))
		self._put("YKN", _int(_get(movement, "foreign_identity_no")))
		self._put("PAN", _text(_get(movement, "passport_no")))
		self._put("KTN", _int(_get(movement, "person_identifier")))
		self._put("TUR", _text(_get(movement, "identity_type")))
		self._put("DTA", _text(_get(movement, "other_description")))
		self._put("YDM", "EVET" if cint(_get(movement, "newborn")) else None)
		return self

	def set_inventory(self, movement) -> "UTSPayloadBuilder":
		self._put("ENT", _date(_get(movement, "inventory_date")))
		self._put("KAT", _date(_get(movement, "last_calibration_date")))
		self._put("SBT", _date(_get(movement, "last_maintenance_date")))
		return self

	def set_idempotency_key(self, movement, row) -> "UTSPayloadBuilder":
		"""BKKI (Bildiren Kurum Kontrol ID) lets ÜTS reject a repeated notification."""
		name, idx = _get(movement, "name"), _get(row, "idx")
		if name and idx:
			self._put("BKKI", f"{name}-{idx}")
		return self

	def get_payload(self) -> dict:
		payload, self._payload = self._payload, {}
		return payload
