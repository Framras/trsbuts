from trsbuts.constants import MovementType
from trsbuts.UTSNotificationStrategy.AbstractNotification import AbstractNotification
from trsbuts.UTSSpecification.PayloadSpecifications import SerialOnlySpecification


class ServiceProvisionNotification(AbstractNotification):
	"""3.1.25 Hizmet Sunum Bildirimi – sözleşmeyle hastaneye konan demirbaş cihaz (EK-3). Geri alma: 3.1.26 Hizmet Sunum Sonlandırma."""

	movement_type = MovementType.HIZMET_SUNUM
	service = "hizmetSunum"
	product_fields = ("UNO", "LNO", "SNO", "GIT", "KUN", "BNO", "HSK")
	udi_fields = None
	required = ("KUN", "BNO")
	institution_code = "KUN"
	cancel_service = "hizmetSunum/sonlandir"
	tracking_required = False

	def extra_specifications(self, movement, by_udi):
		return [SerialOnlySpecification()]

	def adjust(self, payload, movement, row):
		# BNO is the service contract number here (Sayı), not a document number.
		if str(payload.get("BNO") or "").isdigit():
			payload["BNO"] = int(payload["BNO"])
		return payload
