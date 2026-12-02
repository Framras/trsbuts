from collections.abc import Iterator

from frappe.utils import cint, flt

from trsbuts.UTSDocumentAdapter.UTSLine import UTSLine
from trsbuts.UTSRepository import UTSRepository


class AbstractDocumentAdapter:
	"""Template Method: lines() walks _rows(), skips items not tracked in ÜTS and expands each row from its
	Serial and Batch Bundle (or the legacy serial_no / batch_no fields when use_serial_batch_fields is set)."""

	party_type: str | None = None
	party_field: str | None = None
	qty_field: str = "stock_qty"

	def __init__(self, doc, repository: UTSRepository | None = None):
		self.doc = doc
		self.repo = repository or UTSRepository()

	# -- document facts -----------------------------------------------------------------------------
	@property
	def company(self) -> str:
		return self.doc.company

	@property
	def posting_date(self):
		return self.doc.get("posting_date")

	@property
	def is_return(self) -> bool:
		return bool(cint(self.doc.get("is_return")))

	@property
	def return_against(self) -> str | None:
		return self.doc.get("return_against")

	@property
	def party(self) -> str | None:
		return self.doc.get(self.party_field) if self.party_field else None

	def document_no(self) -> str:
		return self.doc.get("uts_document_no") or self.doc.name

	def skipped(self) -> bool:
		return bool(cint(self.doc.get("uts_skip")))

	# -- template method ----------------------------------------------------------------------------
	def lines(self) -> list[UTSLine]:
		return [line for row in self._rows() for line in self._expand(row)]

	def _rows(self):
		return self.doc.get("items") or []

	def _qty(self, row) -> float:
		return abs(flt(row.get(self.qty_field) or row.get("qty")))

	def _expand(self, row) -> Iterator[UTSLine]:
		info = self.repo.item_info(row.item_code)
		if not info.tracked:
			return
		entries = self._entries(row)
		if not entries:
			# Item tracked in ÜTS but not by batch/serial in ERPNext: cannot be notified unit by unit.
			yield self._line(row, info, None, None, self._qty(row))
			return
		for entry in entries:
			yield self._line(
				row, info, entry.get("batch_no"), entry.get("serial_no"), abs(flt(entry.get("qty"))) or 1
			)

	def _entries(self, row) -> list[dict]:
		if row.get("serial_and_batch_bundle") and not cint(row.get("use_serial_batch_fields")):
			return self.repo.bundle_entries(row.serial_and_batch_bundle)
		serials = [s.strip() for s in (row.get("serial_no") or "").splitlines() if s.strip()]
		if serials:
			return [
				{"serial_no": s, "batch_no": row.get("batch_no") or self.repo.serial_batch(s), "qty": 1}
				for s in serials
			]
		if row.get("batch_no"):
			return [{"batch_no": row.batch_no, "qty": self._qty(row)}]
		return []

	def _line(self, row, info, batch_no, serial_no, qty) -> UTSLine:
		batch = self.repo.batch(batch_no) if batch_no else {}
		if serial_no and not batch:
			dates = self.repo.serial_dates(serial_no)
			batch = {
				"manufacturing_date": dates.get("uts_manufacturing_date"),
				"expiry_date": dates.get("uts_expiry_date"),
			}
		return UTSLine(
			item_code=row.item_code,
			uno=info.product_number,
			qty=1 if serial_no else max(1, round(qty)),
			batch_no=batch_no,
			lno=self.repo.lot_number(batch_no) if batch_no else None,
			serial_no=serial_no,
			urt=batch.get("manufacturing_date"),
			skt=batch.get("expiry_date"),
			origin_country=info.origin_country,
			row_name=row.name,
			system_pack=info.system_pack,
		)
