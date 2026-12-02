from trsbuts.constants import MovementType
from trsbuts.UTSNotificationStrategy.AbstractNotification import AbstractNotification


class ExportNotification(AbstractNotification):
	"""3.1.15 İhracat Bildirimi."""

	movement_type = MovementType.IHRACAT
	service = "ihracat"
	product_fields = ("UNO", "LNO", "SNO", "ADT", "GBN", "BKKI")
	udi_fields = ("UDI", "ADT", "GBN", "BKKI")
	required = ("GBN",)
	outgoing = True
