from frappe.utils import cint

from trsbuts.UTSDocumentAdapter.PurchaseReceiptAdapter import PurchaseReceiptAdapter


class PurchaseInvoiceAdapter(PurchaseReceiptAdapter):
	"""Only a Purchase Invoice that updates stock moves units."""

	def document_no(self) -> str:
		return self.doc.get("uts_document_no") or self.doc.get("bill_no") or self.doc.name

	def skipped(self) -> bool:
		return super().skipped() or not cint(self.doc.get("update_stock"))
