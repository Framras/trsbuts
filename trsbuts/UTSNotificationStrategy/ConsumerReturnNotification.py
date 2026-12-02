from trsbuts.constants import MovementType
from trsbuts.UTSNotificationStrategy.AbstractNotification import AbstractNotification
from trsbuts.UTSSpecification.PayloadSpecifications import AnyOfFieldsSpecification


class ConsumerReturnNotification(AbstractNotification):
	"""3.1.11 Tüketiciden İade Alma Bildirimi."""

	movement_type = MovementType.TUKETICIDEN_IADE_ALMA
	service = "tuketicidenIadeAlma"
	product_fields = ("TID", "ADT", "VKN", "UDI", "UNO", "LNO", "SNO")
	udi_fields = ("UDI", "VKN", "ADT", "TID")
	required = ()
	reference_code = "TID"
	product_required = False
	tracking_required = False

	def extra_specifications(self, movement, by_udi):
		return [AnyOfFieldsSpecification("TID", "UNO", "UDI")]
