from trsbuts.constants import MovementType
from trsbuts.UTSNotificationStrategy.AbstractNotification import AbstractNotification


class ProductionNotification(AbstractNotification):
	"""3.1.1 Üretim Bildirimi – üretici, ürettiği tekil ürünler için."""

	movement_type = MovementType.URETIM
	service = "uretim"
	product_fields = ("UNO", "LNO", "SNO", "URT", "SKT", "ADT", "UDI", "SIP", "KUS", "BKKI")
	udi_fields = None
	required = ("URT",)
	sub_product_code = "SIP"
