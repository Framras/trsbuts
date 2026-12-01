from trsbuts.constants import MovementType
from trsbuts.UTSNotificationStrategy.AbstractNotification import AbstractNotification


class CorrectiveActionNotification(AbstractNotification):
	"""3.1.20 Islah / Düzeltici Faaliyet Bildirimi."""

	movement_type = MovementType.ISLAH_DUZELTICI_FAALIYET
	service = "islahDuzelticiFaaliyet"
	product_fields = ("UNO", "LNO", "SNO", "ADT", "KUN")
	udi_fields = ("UDI", "ADT", "KUN")
	required = ()
	institution_code = "KUN"
