from frappe.utils import flt

from trsbuts.UTSDocumentAdapter.AbstractDocumentAdapter import AbstractDocumentAdapter
from trsbuts.UTSDocumentAdapter.UTSLine import UTSLine


class StockEntryAdapter(AbstractDocumentAdapter):
	qty_field = "transfer_qty"
	direction = "none"

	@property
	def purpose(self) -> str:
		return self.doc.get("purpose") or ""

	def finished_lines(self) -> list[UTSLine]:
		return [l for r in self._rows() if r.get("is_finished_item") for l in self._expand(r)]

	def consumed_lines(self) -> list[UTSLine]:
		return [
			l
			for r in self._rows()
			if r.get("s_warehouse") and not r.get("is_finished_item")
			for l in self._expand(r)
		]

	def outgoing_lines(self) -> list[UTSLine]:
		return [l for r in self._rows() if r.get("s_warehouse") for l in self._expand(r)]

	def incoming_lines(self) -> list[UTSLine]:
		return [
			l
			for r in self._rows()
			if r.get("t_warehouse") and not r.get("s_warehouse")
			for l in self._expand(r)
		]

	def finished_qty(self, item_code: str) -> float:
		return sum(
			flt(r.get("transfer_qty"))
			for r in self._rows()
			if r.get("is_finished_item") and r.item_code == item_code
		)
