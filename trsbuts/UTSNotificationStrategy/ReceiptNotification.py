from trsbuts.constants import MovementType
from trsbuts.UTSNotificationStrategy.AbstractNotification import AbstractNotification
from trsbuts.UTSSpecification.PayloadSpecifications import AnyOfFieldsSpecification


class ReceiptNotification(AbstractNotification):
	"""3.1.6 Alma Bildirimi – kendisine verilen tekil ürünleri kabul. İptali yoktur."""

	movement_type = MovementType.ALMA
	service = "alma"
	product_fields = ("VBI", "ADT", "GKK", "UDI", "UNO", "LNO", "SNO")
	udi_fields = ("UDI", "ADT", "GKK", "VBI")
	required = ()
	institution_code = "GKK"
	reference_code = "VBI"
	cancellable = False
	product_required = False
	tracking_required = False

	def extra_specifications(self, movement, by_udi):
		return [AnyOfFieldsSpecification("VBI", "UNO", "UDI")]
