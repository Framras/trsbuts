from trsbuts.constants import MovementType
from trsbuts.UTSNotificationStrategy.AbstractNotification import AbstractNotification


class DeliveryNotification(AbstractNotification):
	"""3.1.4 Verme Bildirimi – ÜTS'de kayıtlı kuruma satış, hibe, iade."""

	movement_type = MovementType.VERME
	service = "verme"
	product_fields = ("UNO", "LNO", "SNO", "ADT", "KUN", "BNO", "GIT", "BEN")
	udi_fields = ("UDI", "ADT", "KUN", "BNO", "GIT", "BEN")
	required = ("KUN", "BNO")
	institution_code = "KUN"
	outgoing = True
