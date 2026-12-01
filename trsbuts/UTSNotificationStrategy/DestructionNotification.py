from trsbuts.constants import DESTRUCTION_REASONS, MovementType
from trsbuts.UTSNotificationStrategy.AbstractNotification import AbstractNotification


class DestructionNotification(AbstractNotification):
	"""3.1.21 İmha / Bertaraf Bildirimi."""

	movement_type = MovementType.IMHA_BERTARAF
	service = "imhaBertaraf"
	product_fields = ("UNO", "LNO", "SNO", "ADT", "GRK", "DGA", "BNO")
	udi_fields = ("UDI", "ADT", "GRK", "DGA", "BNO")
	required = ("GRK", "BNO")
	uses_reason = True
	reason_choices = tuple(DESTRUCTION_REASONS)
