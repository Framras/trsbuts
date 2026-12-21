"""ÜTS data for e-Fatura lines (GİB 'ILAC_TIBBICIHAZ' scenario, mandatory since 01.10.2026).

Each Sales Invoice item that is tracked in ÜTS yields one entry per serial number / batch with
UNO (ürün numarası), LNO (lot), SNO (seri) and URT (üretim tarihi) – for trebelge or another e-invoice integrator.
"""

import frappe
from frappe.utils import getdate

from trsbuts.UTSDocumentAdapter.AbstractDocumentAdapter import AbstractDocumentAdapter


class _InvoiceLinesAdapter(AbstractDocumentAdapter):
	"""Like the Sales Invoice adapter but also when stock is updated by a Delivery Note (on the invoice of a
	purchase return, by a Purchase Receipt)."""

	def _entries(self, row):
		entries = super()._entries(row)
		for field, doctype in (("dn_detail", "Delivery Note Item"), ("pr_detail", "Purchase Receipt Item")):
			if not entries and row.get(field):
				entries = super()._entries(frappe.get_doc(doctype, row.get(field)))
		return entries

	def row_lines(self, row):
		return list(self._expand(row))


SCHEME = "TIBBICIHAZ"


def line_ids(row) -> list[tuple[str, str]] | None:
	"""trebelge's hook ``trebelge_medicine_line_ids``: the (ID, schemeID) of an invoice row in the
	ILAC_TIBBICIHAZ scenario, one per serial number or lot, as GİB's guide (İlaç ve Tıbbi Cihaz Teslimlerine
	İlişkin Fatura Teknik Kılavuzu v1.2, 2.1.2) writes them: (UNO)…(LNO)…(SNO)…(URT)YYMMDD, without SNO for a
	lot. The row's own ÜTS Kimlikleri (as read from the pack) are written as they are. None: not a device
	tracked in ÜTS. Empty: a tracked one with a part missing, which trebelge reports."""
	typed = [line.strip() for line in (row.get("uts_ids") or "").splitlines() if line.strip()]
	if typed:
		return [(value, SCHEME) for value in typed]
	if not row.get("item_code"):
		return None
	lines = _InvoiceLinesAdapter(None).row_lines(row)
	if not lines:
		return None
	if not all(line.uno and line.lno and line.urt for line in lines):
		return []
	ids = [
		f"(UNO){line.uno}(LNO){line.lno}"
		+ (f"(SNO){line.serial_no}" if line.serial_no else "")
		+ f"(URT){getdate(line.urt).strftime('%y%m%d')}"
		for line in lines
	]
	return [(value, SCHEME) for value in dict.fromkeys(ids)]  # a lot split over entries is written once


@frappe.whitelist()
def get_invoice_uts_lines(sales_invoice: str) -> list[dict]:
	doc = frappe.get_doc("Sales Invoice", sales_invoice)
	doc.check_permission("read")
	out = []
	for line in _InvoiceLinesAdapter(doc).lines():
		out.append(
			{
				"sales_invoice_item": line.row_name,
				"item_code": line.item_code,
				"UNO": line.uno,
				"LNO": line.lno,
				"SNO": line.serial_no,
				"URT": str(line.urt) if line.urt else None,
				"ADT": line.qty,
			}
		)
	return out
