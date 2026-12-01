from trsbuts.constants import IDENTITY_TYPES, MovementType
from trsbuts.UTSNotificationStrategy.AbstractNotification import AbstractNotification


class TemporaryUseNotification(AbstractNotification):
	"""3.1.12 Geçici Kullanıma Verme Bildirimi – hastaya geçici süreliğine verilen ürün."""

	movement_type = MovementType.GECICI_KULLANIMA_VERME
	service = "geciciKullanimaVerme"
	product_fields = (
		"UNO",
		"LNO",
		"SNO",
		"ADT",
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
	)
	udi_fields = ("UDI", "ADT", "TUA", "TUS", "TKN", "YKN", "PAN", "GIT", "KTN", "TUR", "DTA", "YDM")
	required = ("TUA", "TUS", "GIT")
	person_name_codes = ("TUA", "TUS")
	identity_choices = tuple(IDENTITY_TYPES)
	outgoing = True
	requires_manual_data = True
