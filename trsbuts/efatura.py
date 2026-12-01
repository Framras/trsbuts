"""ÜTS data for e-Fatura lines (GİB 'ILAC_TIBBICIHAZ' scenario, mandatory since 01.10.2026).

Each Sales Invoice item that is tracked in ÜTS yields one entry per serial number / batch with
UNO (ürün numarası), LNO (lot), SNO (seri) and URT (üretim tarihi) – for trebelge or another e-invoice integrator.
"""

import frappe

from trsbuts.UTSDocumentAdapter.AbstractDocumentAdapter import AbstractDocumentAdapter


class _InvoiceLinesAdapter(AbstractDocumentAdapter):
	"""Like the Sales Invoice adapter but also when stock is updated by a Delivery Note."""

	def _entries(self, row):
		entries = super()._entries(row)
		if entries or not row.get("dn_detail"):
			return entries
		dn_row = frappe.get_doc("Delivery Note Item", row.dn_detail)
		return super()._entries(dn_row)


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
