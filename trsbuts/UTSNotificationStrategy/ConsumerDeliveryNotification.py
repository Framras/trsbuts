from trsbuts.constants import IDENTITY_TYPES, MovementType
from trsbuts.UTSNotificationStrategy.AbstractNotification import AbstractNotification


class ConsumerDeliveryNotification(AbstractNotification):
	"""3.1.10 Tüketiciye Verme Bildirimi – satış merkezi, vatandaşa satış."""

	movement_type = MovementType.TUKETICIYE_VERME
	service = "tuketiciyeVerme"
	product_fields = (
		"UNO",
		"LNO",
		"SNO",
		"ADT",
		"BEN",
		"TUA",
		"TUS",
		"TKN",
		"YKN",
		"PAN",
		"GIT",
		"KTN",
		"TUR",
		"DTA",
		"YDM",
		"BKKI",
		"KUN",
	)
	udi_fields = (
		"UDI",
		"ADT",
		"BEN",
		"TUA",
		"TUS",
		"TKN",
		"YKN",
		"PAN",
		"GIT",
		"KTN",
		"TUR",
		"DTA",
		"YDM",
		"BKKI",
		"KUN",
	)
	required = ("GIT", "KUN")
	institution_code = "KUN"
	person_name_codes = ("TUA", "TUS")
	identity_choices = tuple(IDENTITY_TYPES)
	outgoing = True
