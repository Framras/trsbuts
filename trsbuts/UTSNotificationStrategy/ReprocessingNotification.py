from trsbuts.constants import MovementType
from trsbuts.UTSNotificationStrategy.AbstractNotification import AbstractNotification


class ReprocessingNotification(AbstractNotification):
	"""3.1.14 Yeniden İşleme Bildirimi – tekil ürünün başka bir üretimde hammadde olarak kullanılması."""

	movement_type = MovementType.YENIDEN_ISLEME
	service = "yenidenIsleme"
	product_fields = ("UNO", "LNO", "SNO", "ADT", "GIT")
	udi_fields = ("UDI", "ADT", "GIT")
	required = ()
