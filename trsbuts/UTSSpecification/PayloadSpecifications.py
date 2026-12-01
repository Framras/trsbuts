"""Rules over a built ÜTS payload (dict keyed by JSON codes such as UNO, LNO, SNO, ADT)."""

import datetime

from trsbuts.constants import OTHER
from trsbuts.UTSSpecification.AbstractSpecification import AbstractSpecification


def _present(value) -> bool:
	return value not in (None, "", [], {})


class RequiredFieldsSpecification(AbstractSpecification):
	def __init__(self, *codes: str):
		self._codes = codes

	def is_satisfied_by(self, payload) -> bool:
		return all(_present(payload.get(c)) for c in self._codes)

	def describe(self, payload) -> str:
		missing = [c for c in self._codes if not _present(payload.get(c))]
		return "Zorunlu alan(lar) eksik: " + ", ".join(missing)


class AnyOfFieldsSpecification(AbstractSpecification):
	"""At least one of the codes must be filled (e.g. VBI or GKK+product for Alma)."""

	def __init__(self, *codes: str):
		self._codes = codes

	def is_satisfied_by(self, payload) -> bool:
		return any(_present(payload.get(c)) for c in self._codes)

	def describe(self, payload) -> str:
		return "Şu alanlardan en az biri gerekli: " + ", ".join(self._codes)


class TrackingSpecification(AbstractSpecification):
	"""Product based notifications: serial tracked units carry SNO (ADT omitted or 1),
	lot tracked units carry LNO and ADT >= 1 (spec 3.1.1, Kılavuz md. 5)."""

	message = "Seri numarası (SNO) ya da lot numarası (LNO) ile adet (ADT) verilmelidir."

	def is_satisfied_by(self, payload) -> bool:
		if _present(payload.get("SNO")):
			return payload.get("ADT") in (None, 1)
		return _present(payload.get("LNO")) and int(payload.get("ADT") or 0) >= 1


class ChoiceSpecification(AbstractSpecification):
	def __init__(self, code: str, choices, required: bool = True):
		self._code = code
		self._choices = tuple(choices)
		self._required = required

	def is_satisfied_by(self, payload) -> bool:
		value = payload.get(self._code)
		if not _present(value):
			return not self._required
		return value in self._choices

	def describe(self, payload) -> str:
		return f"{self._code} şu değerlerden biri olmalı: {', '.join(self._choices)}"


class OtherNeedsDescriptionSpecification(AbstractSpecification):
	"""When a reason/type is DIGER its free text field becomes mandatory (GRK→DGA, TUR→DTA)."""

	def __init__(self, code: str, description_code: str):
		self._code = code
		self._description_code = description_code

	def is_satisfied_by(self, payload) -> bool:
		return payload.get(self._code) != OTHER or _present(payload.get(self._description_code))

	def describe(self, payload) -> str:
		return f"{self._code} = DIGER olduğunda {self._description_code} açıklaması zorunludur."


class NotExpiredSpecification(AbstractSpecification):
	"""Kılavuz md. 27: expired units may only leave with recall or destruction notifications."""

	def __init__(self, on_date: datetime.date | None):
		self._on_date = on_date

	def is_satisfied_by(self, payload) -> bool:
		skt = payload.get("_EXPIRY")
		if not skt or not self._on_date:
			return True
		return str(skt)[:10] >= str(self._on_date)[:10]

	def describe(self, payload) -> str:
		return (
			f"Son kullanma tarihi geçmiş ürün ({payload.get('_EXPIRY')}) için yalnız geri çekme veya "
			"imha/bertaraf bildirimi yapılabilir."
		)


class NotTurkishOriginSpecification(AbstractSpecification):
	"""Kılavuz md. 6-7: origin Türkiye → production, not import."""

	message = "Menşei Türkiye olan ürün için ithalat değil üretim bildirimi yapılır."

	def is_satisfied_by(self, payload) -> bool:
		from trsbuts.constants import TURKIYE_CODE

		return str(payload.get("MEU") or "") != TURKIYE_CODE


class SerialOnlySpecification(AbstractSpecification):
	"""Envanter, hizmet sunum ve tüketim: SNO is mandatory."""

	message = "Bu bildirim yalnız seri numarası (SNO) ile yapılabilir."

	def is_satisfied_by(self, payload) -> bool:
		return _present(payload.get("SNO"))
