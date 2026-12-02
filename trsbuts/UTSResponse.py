"""Value objects for ÜTS answers.

Every ÜTS service answers with the same envelope (spec 3.3 "Bildirim Cevabı"):
	{"SNC": <result>, "MSJ": [{"TIP": "BILGI|UYARI|HATA", "MET": "...", "KOD": 123, "MPA": [...]}]}
For movement notifications SNC is the new notification id (BID); for offset queries it is {"LST": [...], "OFF": "..."}.
"""

import json
from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class UTSMessage:
	type: str
	text: str
	code: Any = None
	params: tuple = ()

	@property
	def is_error(self) -> bool:
		return (self.type or "").upper() == "HATA"

	def __str__(self) -> str:
		code = f"[{self.code}] " if self.code not in (None, "") else ""
		return f"{code}{self.text}"

	@classmethod
	def from_dict(cls, raw: dict) -> "UTSMessage":
		return cls(
			type=raw.get("TIP") or "",
			text=raw.get("MET") or "",
			code=raw.get("KOD"),
			params=tuple(raw.get("MPA") or ()),
		)


class UTSError(Exception):
	"""Raised when ÜTS refuses a call or cannot be reached."""

	def __init__(self, message: str, messages: tuple[UTSMessage, ...] = (), http_status: int | None = None):
		super().__init__(message)
		self.messages = messages
		self.http_status = http_status

	@property
	def codes(self) -> list:
		return [m.code for m in self.messages if m.code not in (None, "")]


@dataclass(frozen=True)
class UTSResponse:
	http_status: int
	body: Any
	messages: tuple[UTSMessage, ...] = field(default_factory=tuple)

	@classmethod
	def parse(cls, http_status: int, text: str) -> "UTSResponse":
		try:
			body = json.loads(text) if text else None
		except ValueError:
			body = text
		messages = ()
		if isinstance(body, dict) and isinstance(body.get("MSJ"), list):
			messages = tuple(UTSMessage.from_dict(m) for m in body["MSJ"] if isinstance(m, dict))
		return cls(http_status=http_status, body=body, messages=messages)

	@property
	def ok(self) -> bool:
		return 200 <= self.http_status < 300 and not self.errors

	@property
	def errors(self) -> tuple[UTSMessage, ...]:
		return tuple(m for m in self.messages if m.is_error)

	@property
	def warnings(self) -> tuple[UTSMessage, ...]:
		return tuple(m for m in self.messages if not m.is_error)

	@property
	def result(self) -> Any:
		"""SNC when the envelope is used, otherwise the whole body (firma/ürün sorgulama answer plain JSON)."""
		if isinstance(self.body, dict) and "SNC" in self.body:
			return self.body["SNC"]
		return self.body

	@property
	def notification_id(self) -> str | None:
		result = self.result
		return result if isinstance(result, str) and result else None

	def raise_for_error(self) -> "UTSResponse":
		if self.ok:
			return self
		if self.errors:
			text = "; ".join(str(m) for m in self.errors)
		elif isinstance(self.body, str) and self.body:
			text = self.body[:500]
		else:
			text = f"HTTP {self.http_status}"
		raise UTSError(text, self.errors, self.http_status)
