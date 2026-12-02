from trsbuts.constants import MovementType
from trsbuts.UTSNotificationStrategy.AbstractNotification import AbstractNotification


class ConsumptionNotification(AbstractNotification):
	"""3.1.24 Tüketim Bildirimi – sağlık hizmet sunucusu veya sözleşmeli tıbbi hizmet sağlayıcı (EK-3)."""

	movement_type = MovementType.TUKETIM
	service = "tuketim"
	product_fields = ("UNO", "LNO", "SNO", "TYK", "GIT", "ADT", "BNO")
	udi_fields = None
	required = ()
	outgoing = True

	def adjust(self, payload, movement, row):
		# BNO is the service contract number here (Sayı), not a document number.
		if str(payload.get("BNO") or "").isdigit():
			payload["BNO"] = int(payload["BNO"])
		return payload
