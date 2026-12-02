from trsbuts.constants import MovementType
from trsbuts.UTSNotificationStrategy.AbstractNotification import AbstractNotification
from trsbuts.UTSSpecification.PayloadSpecifications import SerialOnlySpecification


class InventoryNotification(AbstractNotification):
	"""3.1.23 Envanter Bildirimi – demirbaş tıbbi cihazlar (EK-1). Yalnız seri numarası ile."""

	movement_type = MovementType.ENVANTER
	service = "envanter"
	product_fields = ("UIK", "UNO", "LNO", "SNO", "ENT", "KAT", "SBT", "ADT")
	udi_fields = None
	required = ("UIK", "ENT")
	uses_inventory = True
	tracking_required = False

	def extra_specifications(self, movement, by_udi):
		return [SerialOnlySpecification()]
