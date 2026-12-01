from trsbuts.constants import MovementType
from trsbuts.UTSNotificationStrategy.AbstractNotification import AbstractNotification


class ReturnToOriginNotification(AbstractNotification):
	"""3.1.16 Mahrecine İade Etme Bildirimi – ithalatçının ithal ettiği ürünü iadesi."""

	movement_type = MovementType.MAHRECINE_IADE_ETME
	service = "mahrecineIadeEtme"
	product_fields = ("UNO", "LNO", "SNO", "ADT", "GBN")
	udi_fields = ("UDI", "ADT", "GBN")
	required = ("GBN",)
