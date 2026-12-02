from trsbuts.constants import MovementType
from trsbuts.UTSNotificationStrategy.AbstractNotification import AbstractNotification


class UnregisteredPlaceDeliveryNotification(AbstractNotification):
	"""3.1.7 ÜTS'de Tanımsız Yere Verme Bildirimi – ÜTS'de tanımlı olmayan yere (AVM, havalimanı vb.)."""

	movement_type = MovementType.TANIMSIZ_YERE_VERME
	service = "utsdeTanimsizYereVerme"
	product_fields = ("UNO", "LNO", "SNO", "ADT", "VKN", "BNO", "BEN")
	udi_fields = ("UDI", "ADT", "VKN", "BNO", "BEN")
	required = ("VKN", "BNO")
	outgoing = True
