from trsbuts.constants import MovementType
from trsbuts.UTSNotificationStrategy.AbstractNotification import AbstractNotification
from trsbuts.UTSSpecification.PayloadSpecifications import NotTurkishOriginSpecification


class AuthorizedDealerImportNotification(AbstractNotification):
	"""3.1.3 Yetkili Bayi ile İthalat Bildirimi – ithalatçının yetki verdiği bayi."""

	movement_type = MovementType.ITHALAT_YETKILI_BAYI
	service = "ithalat/yetkiliBayiIle"
	product_fields = (
		"UIK",
		"UNO",
		"LNO",
		"SNO",
		"URT",
		"SKT",
		"ITT",
		"ADT",
		"UDI",
		"IEU",
		"MEU",
		"GBN",
		"KUS",
	)
	udi_fields = None
	required = ("UIK", "URT", "IEU", "MEU")
	cancel_service = "ithalat/iptal"

	def extra_specifications(self, movement, by_udi):
		return [NotTurkishOriginSpecification()]
