from trsbuts.constants import HEK_TYPES, MovementType
from trsbuts.UTSNotificationStrategy.AbstractNotification import AbstractNotification


class WasteLossNotification(AbstractNotification):
	"""3.1.17 HEK / Zayiat Bildirimi."""

	movement_type = MovementType.HEK_ZAYIAT
	service = "hekZayiat"
	product_fields = ("UNO", "LNO", "SNO", "ADT", "TUR", "DTA")
	udi_fields = ("UDI", "ADT", "TUR", "DTA")
	required = ("TUR",)
	uses_hek_type = True
	hek_type_choices = tuple(HEK_TYPES)
