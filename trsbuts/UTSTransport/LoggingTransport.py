import json
import time

import frappe

from trsbuts.constants import REQUEST_LOG_DOCTYPE
from trsbuts.UTSTransport.AbstractTransport import TransportDecorator


class LoggingTransport(TransportDecorator):
	"""Records every call in TR UTS Request Log. The utsToken header is never written."""

	def __init__(self, wrapped, company: str | None, environment: str):
		super().__init__(wrapped)
		self._company = company
		self._environment = environment

	def post(self, url: str, headers: dict, payload: dict) -> tuple[int, str]:
		started = time.monotonic()
		status, text, error = None, "", None
		try:
			status, text = self._wrapped.post(url, headers, payload)
			return status, text
		except Exception as e:
			error = repr(e)
			raise
		finally:
			self._write(url, payload, status, text, error, time.monotonic() - started)

	def _write(self, url, payload, status, text, error, duration):
		try:
			log = frappe.new_doc(REQUEST_LOG_DOCTYPE)
			log.update(
				{
					"company": self._company,
					"environment": self._environment,
					"service": url.split(".gov.tr", 1)[-1],
					"http_status": status,
					"duration": round(duration, 3),
					"request": json.dumps(payload, ensure_ascii=False, indent=1),
					"response": (text or "")[:100000],
					"error": error,
				}
			)
			log.insert(ignore_permissions=True)
		except Exception:
			# Logging must never break the business call.
			frappe.log_error(title="ÜTS request log")
