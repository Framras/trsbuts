from trsbuts.constants import MovementType
from trsbuts.UTSNotificationStrategy.AbstractNotification import AbstractNotification


class CosmeticFirmDeliveryNotification(AbstractNotification):
	"""3.1.5 Kozmetik Firmaya Verme Bildirimi."""

	movement_type = MovementType.KOZMETIK_FIRMAYA_VERME
	service = "kozmetikFirmayaVerme"
	product_fields = ("UNO", "LNO", "SNO", "ADT", "KUN", "BNO", "GIT", "BEN")
	udi_fields = None
	required = ("KUN", "BNO")
	institution_code = "KUN"
	outgoing = True
