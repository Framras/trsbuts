from trsbuts.constants import IDENTITY_TYPES, REMOVAL_REASONS, MovementType
from trsbuts.UTSNotificationStrategy.AbstractNotification import AbstractNotification


class RemovalFromPatientNotification(AbstractNotification):
	"""3.1.22 Hastanın Vücudundan Çıkarma Bildirimi."""

	movement_type = MovementType.HASTANIN_VUCUDUNDAN_CIKARMA
	service = "hastaninVucudundanCikarma"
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
		"GRK",
		"DGA",
		"GIT",
		"KTN",
		"TUR",
		"DTA",
		"YDM",
	)
	udi_fields = (
		"UDI",
		"LNO",
		"SNO",
		"ADT",
		"HAA",
		"HAS",
		"TKN",
		"YKN",
		"PAN",
		"GRK",
		"DGA",
		"GIT",
		"KTN",
		"TUR",
		"DTA",
		"YDM",
	)
	required = ("GRK", "GIT")
	uses_reason = True
	reason_choices = tuple(REMOVAL_REASONS)
	person_name_codes = ("HAA", "HAS")
	identity_choices = tuple(IDENTITY_TYPES)
	requires_manual_data = True
