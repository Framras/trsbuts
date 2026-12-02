"""Assembles the chains. The order of handlers is the business rule, so it is kept in one place."""

from itertools import pairwise

from trsbuts.UTSMovementCoR.AbstractMovementHandler import AbstractMovementHandler
from trsbuts.UTSMovementCoR.AssetHandlers import InventoryHandler
from trsbuts.UTSMovementCoR.IncomingHandlers import (
	AuthorizedDealerImportHandler,
	ImportHandler,
	RegisteredSupplierReceiptHandler,
	UnresolvedIncomingHandler,
)
from trsbuts.UTSMovementCoR.OutgoingHandlers import (
	ConsumerDeliveryHandler,
	CosmeticFirmHandler,
	ExportHandler,
	RecallDeliveryHandler,
	RegisteredDeliveryHandler,
	UnregisteredPlaceDeliveryHandler,
)
from trsbuts.UTSMovementCoR.ReturnHandlers import (
	PURCHASE_RETURN,
	SALES_RETURN,
	OriginalMovementReturnHandler,
	ProfilePurchaseReturnHandler,
	ProfileSalesReturnHandler,
)
from trsbuts.UTSMovementCoR.StockEntryHandlers import ExplicitStockEntryTypeHandler, ManufactureHandler


def _link(*handlers: AbstractMovementHandler) -> AbstractMovementHandler:
	for current, nxt in pairwise(handlers):
		current.set_next(nxt)
	return handlers[0]


def outgoing_chain():
	return _link(
		RecallDeliveryHandler(),
		ExportHandler(),
		ConsumerDeliveryHandler(),
		CosmeticFirmHandler(),
		RegisteredDeliveryHandler(),
		UnregisteredPlaceDeliveryHandler(),
	)


def sales_return_chain():
	return _link(OriginalMovementReturnHandler(SALES_RETURN), ProfileSalesReturnHandler())


def incoming_chain():
	return _link(
		RegisteredSupplierReceiptHandler(),
		AuthorizedDealerImportHandler(),
		ImportHandler(),
		UnresolvedIncomingHandler(),
	)


def purchase_return_chain():
	return _link(OriginalMovementReturnHandler(PURCHASE_RETURN), ProfilePurchaseReturnHandler())


def stock_entry_chain():
	return _link(ManufactureHandler(), ExplicitStockEntryTypeHandler())


def asset_chain():
	return InventoryHandler()


def chain_for(adapter) -> AbstractMovementHandler | None:
	direction = getattr(adapter, "direction", None)
	if adapter.doc.doctype == "Asset":
		return asset_chain()
	if adapter.doc.doctype == "Stock Entry":
		return stock_entry_chain()
	if direction == "out":
		return sales_return_chain() if adapter.is_return else outgoing_chain()
	if direction == "in":
		return purchase_return_chain() if adapter.is_return else incoming_chain()
	return None
