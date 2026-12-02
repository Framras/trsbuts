from frappe.utils import cint

from trsbuts.UTSDocumentAdapter.DeliveryNoteAdapter import DeliveryNoteAdapter


class SalesInvoiceAdapter(DeliveryNoteAdapter):
	"""Only a Sales Invoice that updates stock moves units (otherwise the Delivery Note notifies)."""

	def skipped(self) -> bool:
		return super().skipped() or not cint(self.doc.get("update_stock"))
