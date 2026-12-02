from trsbuts.constants import IDENTITY_TYPES, MovementType
from trsbuts.UTSNotificationStrategy.AbstractNotification import AbstractNotification


class UsageNotification(AbstractNotification):
	"""3.1.9 Kullanım Bildirimi – sağlık hizmet sunucusu, hastaya kullanılan tekil ürün için."""

	movement_type = MovementType.KULLANIM
	service = "kullanim"
	product_fields = (
		"UNO",
		"LNO",
		"SNO",
		"ADT",
		"HAA",
		"HAS",
		"TKN",
		"YKN",
		"PAN",
		"GIT",
		"KTN",
		"TUR",
		"DTA",
		"YDM",
		"BKKI",
	)
	udi_fields = ("UDI", "ADT", "HAA", "HAS", "TKN", "YKN", "PAN", "GIT", "KTN", "TUR", "DTA", "YDM", "BKKI")
	required = ("GIT",)
	person_name_codes = ("HAA", "HAS")
	identity_choices = tuple(IDENTITY_TYPES)
	outgoing = True
	requires_manual_data = True
