from frappe import _

from trsbuts.constants import NOTIFICATION_ROOT
from trsbuts.UTSPayloadBuilder.UTSPayloadDirector import UTSPayloadDirector
from trsbuts.UTSSpecification.AbstractSpecification import AbstractSpecification
from trsbuts.UTSSpecification.PayloadSpecifications import (
	ChoiceSpecification,
	NotExpiredSpecification,
	OtherNeedsDescriptionSpecification,
	RequiredFieldsSpecification,
	TrackingSpecification,
)


class UTSPayloadError(Exception):
	pass


class AbstractNotification:
	"""Base strategy. Concrete classes only declare data; behaviour lives in the template methods."""

	movement_type: str = ""
	service: str = ""  # path segment under /UTS/uh/rest/bildirim/
	product_fields: tuple[str, ...] = ()  # codes accepted by .../<service>/ekle
	udi_fields: tuple[str, ...] | None = None  # codes accepted by .../<service>/ekle/essizKimlik
	required: tuple[str, ...] = ()  # mandatory header codes (besides product tracking)
	institution_code: str | None = None  # KUN / GKK
	reference_code: str | None = None  # VBI / GVI / GKI / UTI / TID
	sub_product_code: str | None = None  # SIP / KUS
	uses_reason: bool = False
	reason_choices: tuple[str, ...] = ()
	uses_hek_type: bool = False
	hek_type_choices: tuple[str, ...] = ()
	person_name_codes: tuple[str, str] | None = None  # (HAA, HAS) or (TUA, TUS)
	identity_choices: tuple[str, ...] = ()
	uses_inventory: bool = False
	cancellable: bool = True
	cancel_service: str | None = None  # defaults to <service>/iptal
	outgoing: bool = False  # unit leaves our stock → expiry rule applies
	requires_manual_data: bool = False  # created as draft from ERPNext documents (patient data etc.)
	tracking_required: bool = True
	product_required: bool = True  # UNO mandatory on the product path

	def __init__(self, director: UTSPayloadDirector | None = None):
		self._director = director or UTSPayloadDirector()

	# -- paths ---------------------------------------------------------------------------------------
	def notify_path(self, by_udi: bool = False) -> str:
		path = f"{NOTIFICATION_ROOT}/{self.service}/ekle"
		return path + "/essizKimlik" if by_udi else path

	def cancel_path(self) -> str | None:
		if not self.cancellable:
			return None
		return f"{NOTIFICATION_ROOT}/{self.cancel_service or self.service + '/iptal'}"

	def supports_udi(self) -> bool:
		return self.udi_fields is not None

	def uses_udi_for(self, row) -> bool:
		uno = getattr(row, "uno", None) if not isinstance(row, dict) else row.get("uno")
		udi = getattr(row, "udi", None) if not isinstance(row, dict) else row.get("udi")
		return self.supports_udi() and bool(udi) and not uno

	# -- template method -----------------------------------------------------------------------------
	def build(self, movement, row) -> tuple[str, dict]:
		"""Return (service path, payload) for one movement row, or raise UTSPayloadError."""
		by_udi = self.uses_udi_for(row)
		candidate = self._director.make(self, movement, row, by_udi)
		problems = [p for p in (s.failure(candidate) for s in self.specifications(movement, by_udi)) if p]
		if problems:
			raise UTSPayloadError("; ".join(problems))
		allowed = self.udi_fields if by_udi else self.product_fields
		payload = {code: candidate[code] for code in allowed if code in candidate}
		return self.notify_path(by_udi), self.adjust(payload, movement, row)

	def cancel(self, notification_id: str) -> tuple[str, dict]:
		path = self.cancel_path()
		if not path:
			raise UTSPayloadError(_("{0} bildiriminin iptali yoktur (spec 3.2).").format(self.movement_type))
		return path, {"BID": notification_id}

	# -- hooks ---------------------------------------------------------------------------------------
	def specifications(self, movement, by_udi: bool) -> list[AbstractSpecification]:
		specs: list[AbstractSpecification] = []
		if self.required:
			specs.append(RequiredFieldsSpecification(*self.required))
		if by_udi:
			specs.append(RequiredFieldsSpecification("UDI"))
		else:
			if self.product_required:
				specs.append(RequiredFieldsSpecification("UNO"))
			if self.tracking_required:
				specs.append(TrackingSpecification())
		if self.uses_reason and self.reason_choices:
			specs.append(ChoiceSpecification("GRK", self.reason_choices, required="GRK" in self.required))
			specs.append(OtherNeedsDescriptionSpecification("GRK", "DGA"))
		if self.uses_hek_type and self.hek_type_choices:
			specs.append(ChoiceSpecification("TUR", self.hek_type_choices))
			specs.append(OtherNeedsDescriptionSpecification("TUR", "DTA"))
		if self.person_name_codes and self.identity_choices:
			specs.append(ChoiceSpecification("TUR", self.identity_choices, required=False))
			specs.append(OtherNeedsDescriptionSpecification("TUR", "DTA"))
		if self.outgoing:
			posting_date = (
				getattr(movement, "posting_date", None)
				if not isinstance(movement, dict)
				else movement.get("posting_date")
			)
			specs.append(NotExpiredSpecification(posting_date))
		return specs + self.extra_specifications(movement, by_udi)

	def extra_specifications(self, movement, by_udi: bool) -> list[AbstractSpecification]:
		return []

	def adjust(self, payload: dict, movement, row) -> dict:
		"""Last chance for a strategy to reshape the payload."""
		return payload

	def __repr__(self) -> str:
		return f"<{type(self).__name__} {self.movement_type}>"
