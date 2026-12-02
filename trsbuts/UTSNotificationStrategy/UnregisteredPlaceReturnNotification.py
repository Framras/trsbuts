from trsbuts.constants import MovementType
from trsbuts.UTSNotificationStrategy.AbstractNotification import AbstractNotification
from trsbuts.UTSSpecification.PayloadSpecifications import AnyOfFieldsSpecification


class UnregisteredPlaceReturnNotification(AbstractNotification):
	"""3.1.8 ÜTS'de Tanımsız Yerden İade Alma Bildirimi."""

	movement_type = MovementType.TANIMSIZ_YERDEN_IADE_ALMA
	service = "utsdeTanimsizYerdenIadeAlma"
	product_fields = ("UTI", "ADT", "UDI", "UNO", "LNO", "SNO")
	udi_fields = ("UDI", "ADT", "UTI")
	required = ()
	reference_code = "UTI"
	product_required = False
	tracking_required = False

	def extra_specifications(self, movement, by_udi):
		return [AnyOfFieldsSpecification("UTI", "UNO", "UDI")]
