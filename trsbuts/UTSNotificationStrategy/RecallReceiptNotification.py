from trsbuts.constants import MovementType
from trsbuts.UTSNotificationStrategy.AbstractNotification import AbstractNotification


class RecallReceiptNotification(AbstractNotification):
	"""3.1.19 Geri Çekme Alma Bildirimi. İptali yoktur."""

	movement_type = MovementType.GERI_CEKME_ALMA
	service = "geriCekmeAlma"
	product_fields = ("GVI", "ADT", "GKK", "UDI", "UNO", "LNO", "SNO")
	udi_fields = ("UDI", "ADT", "GKK", "GVI")
	required = ("GVI",)
	institution_code = "GKK"
	reference_code = "GVI"
	cancellable = False
	product_required = False
	tracking_required = False
