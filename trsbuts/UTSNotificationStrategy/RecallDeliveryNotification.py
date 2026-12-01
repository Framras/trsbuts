from trsbuts.constants import MovementType
from trsbuts.UTSNotificationStrategy.AbstractNotification import AbstractNotification


class RecallDeliveryNotification(AbstractNotification):
	"""3.1.18 Geri Çekme Verme Bildirimi – geri çekme kararı olan ürünlerin hareketi."""

	movement_type = MovementType.GERI_CEKME_VERME
	service = "geriCekmeVerme"
	product_fields = ("UNO", "LNO", "SNO", "ADT", "KUN", "BNO")
	udi_fields = ("UDI", "ADT", "KUN", "BNO")
	required = ("KUN", "BNO")
	institution_code = "KUN"
