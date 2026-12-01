from trsbuts.UTSDocumentAdapter.AbstractDocumentAdapter import AbstractDocumentAdapter


class DeliveryNoteAdapter(AbstractDocumentAdapter):
	party_type = "Customer"
	party_field = "customer"
	direction = "out"

	def party_address(self) -> str | None:
		return self.doc.get("shipping_address_name") or self.doc.get("customer_address")
