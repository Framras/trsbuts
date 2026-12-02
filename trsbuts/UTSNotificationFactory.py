"""Factory (registry) pattern: movement type label → notification strategy instance."""

from trsbuts.UTSNotificationStrategy.AbstractNotification import AbstractNotification
from trsbuts.UTSNotificationStrategy.AuthorizedDealerImportNotification import (
	AuthorizedDealerImportNotification,
)
from trsbuts.UTSNotificationStrategy.ConsumerDeliveryNotification import ConsumerDeliveryNotification
from trsbuts.UTSNotificationStrategy.ConsumerReturnNotification import ConsumerReturnNotification
from trsbuts.UTSNotificationStrategy.ConsumptionNotification import ConsumptionNotification
from trsbuts.UTSNotificationStrategy.CorrectiveActionNotification import CorrectiveActionNotification
from trsbuts.UTSNotificationStrategy.CosmeticFirmDeliveryNotification import CosmeticFirmDeliveryNotification
from trsbuts.UTSNotificationStrategy.DeliveryNotification import DeliveryNotification
from trsbuts.UTSNotificationStrategy.DestructionNotification import DestructionNotification
from trsbuts.UTSNotificationStrategy.ExportNotification import ExportNotification
from trsbuts.UTSNotificationStrategy.ImportNotification import ImportNotification
from trsbuts.UTSNotificationStrategy.InventoryNotification import InventoryNotification
from trsbuts.UTSNotificationStrategy.NullNotification import NullNotification
from trsbuts.UTSNotificationStrategy.ProductionNotification import ProductionNotification
from trsbuts.UTSNotificationStrategy.RecallDeliveryNotification import RecallDeliveryNotification
from trsbuts.UTSNotificationStrategy.RecallReceiptNotification import RecallReceiptNotification
from trsbuts.UTSNotificationStrategy.ReceiptNotification import ReceiptNotification
from trsbuts.UTSNotificationStrategy.RemovalFromPatientNotification import RemovalFromPatientNotification
from trsbuts.UTSNotificationStrategy.ReprocessingNotification import ReprocessingNotification
from trsbuts.UTSNotificationStrategy.ReturnToOriginNotification import ReturnToOriginNotification
from trsbuts.UTSNotificationStrategy.ServiceProvisionNotification import ServiceProvisionNotification
from trsbuts.UTSNotificationStrategy.TemporaryUseNotification import TemporaryUseNotification
from trsbuts.UTSNotificationStrategy.UnregisteredPlaceDeliveryNotification import (
	UnregisteredPlaceDeliveryNotification,
)
from trsbuts.UTSNotificationStrategy.UnregisteredPlaceReturnNotification import (
	UnregisteredPlaceReturnNotification,
)
from trsbuts.UTSNotificationStrategy.UsageNotification import UsageNotification
from trsbuts.UTSNotificationStrategy.WasteLossNotification import WasteLossNotification
from trsbuts.UTSNotificationStrategy.WithdrawalFromUseNotification import WithdrawalFromUseNotification

STRATEGIES: tuple[type[AbstractNotification], ...] = (
	ProductionNotification,
	ImportNotification,
	AuthorizedDealerImportNotification,
	DeliveryNotification,
	CosmeticFirmDeliveryNotification,
	ReceiptNotification,
	UnregisteredPlaceDeliveryNotification,
	UnregisteredPlaceReturnNotification,
	UsageNotification,
	ConsumerDeliveryNotification,
	ConsumerReturnNotification,
	TemporaryUseNotification,
	WithdrawalFromUseNotification,
	ReprocessingNotification,
	ExportNotification,
	ReturnToOriginNotification,
	WasteLossNotification,
	RecallDeliveryNotification,
	RecallReceiptNotification,
	CorrectiveActionNotification,
	DestructionNotification,
	RemovalFromPatientNotification,
	InventoryNotification,
	ConsumptionNotification,
	ServiceProvisionNotification,
)


class UTSNotificationFactory:
	_registry: dict[str, type[AbstractNotification]] = {cls.movement_type: cls for cls in STRATEGIES}

	@classmethod
	def create(cls, movement_type: str | None) -> AbstractNotification:
		strategy = cls._registry.get(movement_type or "")
		return strategy() if strategy else NullNotification()

	@classmethod
	def register(cls, strategy: type[AbstractNotification]) -> None:
		"""Extension point for other apps (e.g. a new ÜTS service)."""
		cls._registry[strategy.movement_type] = strategy

	@classmethod
	def movement_types(cls) -> list[str]:
		return list(cls._registry)
