from trsbuts.constants import MovementType
from trsbuts.UTSNotificationStrategy.AbstractNotification import AbstractNotification


class WithdrawalFromUseNotification(AbstractNotification):
	"""3.1.13 Kullanımdan Alma Bildirimi – geçici kullanıma verilen ürünün geri alınması."""

	movement_type = MovementType.KULLANIMDAN_ALMA
	service = "kullanimdanAlma"
	product_fields = ("GKI", "ADT", "UDI", "UNO", "LNO", "SNO")
	udi_fields = ("UDI", "ADT", "GKI")
	required = ("GKI",)
	reference_code = "GKI"
	product_required = False
	tracking_required = False
	requires_manual_data = True
