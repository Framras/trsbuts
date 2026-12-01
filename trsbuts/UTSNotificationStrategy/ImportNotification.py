from trsbuts.constants import MovementType
from trsbuts.UTSNotificationStrategy.AbstractNotification import AbstractNotification
from trsbuts.UTSSpecification.PayloadSpecifications import NotTurkishOriginSpecification


class ImportNotification(AbstractNotification):
	"""3.1.2 İthalat Bildirimi – ithalatçı, ithal ettiği tekil ürünler için."""

	movement_type = MovementType.ITHALAT
	service = "ithalat"
	product_fields = (
		"UNO",
		"LNO",
		"SNO",
		"URT",
		"SKT",
		"ITT",
		"ADT",
		"UDI",
		"IEU",
		"MEU",
		"GBN",
		"KUS",
		"BKKI",
	)
	udi_fields = None
	required = ("URT", "IEU", "MEU")

	def extra_specifications(self, movement, by_udi):
		return [NotTurkishOriginSpecification()]
