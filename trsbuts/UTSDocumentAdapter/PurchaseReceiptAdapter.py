from trsbuts.UTSDocumentAdapter.AbstractDocumentAdapter import AbstractDocumentAdapter


class PurchaseReceiptAdapter(AbstractDocumentAdapter):
	party_type = "Supplier"
	party_field = "supplier"
	direction = "in"

	def document_no(self) -> str:
		return self.doc.get("uts_document_no") or self.doc.get("supplier_delivery_note") or self.doc.name

	def party_address(self) -> str | None:
		return self.doc.get("supplier_address")
