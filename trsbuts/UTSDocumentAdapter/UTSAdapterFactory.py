from trsbuts.UTSDocumentAdapter.AbstractDocumentAdapter import AbstractDocumentAdapter
from trsbuts.UTSDocumentAdapter.AssetAdapter import AssetAdapter
from trsbuts.UTSDocumentAdapter.DeliveryNoteAdapter import DeliveryNoteAdapter
from trsbuts.UTSDocumentAdapter.PurchaseInvoiceAdapter import PurchaseInvoiceAdapter
from trsbuts.UTSDocumentAdapter.PurchaseReceiptAdapter import PurchaseReceiptAdapter
from trsbuts.UTSDocumentAdapter.SalesInvoiceAdapter import SalesInvoiceAdapter
from trsbuts.UTSDocumentAdapter.StockEntryAdapter import StockEntryAdapter

ADAPTERS: dict[str, type[AbstractDocumentAdapter]] = {
	"Purchase Receipt": PurchaseReceiptAdapter,
	"Purchase Invoice": PurchaseInvoiceAdapter,
	"Delivery Note": DeliveryNoteAdapter,
	"Sales Invoice": SalesInvoiceAdapter,
	"Stock Entry": StockEntryAdapter,
	"Asset": AssetAdapter,
}


def adapter_for(doc, repository=None) -> AbstractDocumentAdapter | None:
	cls = ADAPTERS.get(doc.doctype)
	return cls(doc, repository) if cls else None
