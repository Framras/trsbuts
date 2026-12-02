"""Facade + Singleton: one connection per (company, environment) and request.

The connection hides the settings lookup, the token, the base URL and the decorated transport stack:
	LoggingTransport( RetryTransport( HttpTransport ) )
"""

import frappe
from frappe import _
from frappe.utils import cint
from frappe.utils.password import get_decrypted_password

from trsbuts.constants import (
	COMPANY_SETTINGS_DOCTYPE,
	CONTENT_TYPE,
	PRODUCTION_SERVER,
	SETTINGS_DOCTYPE,
	TEST_SERVER,
)
from trsbuts.request_cache import request_cache
from trsbuts.UTSResponse import UTSError, UTSResponse
from trsbuts.UTSTransport.AbstractTransport import AbstractTransport
from trsbuts.UTSTransport.HttpTransport import HttpTransport
from trsbuts.UTSTransport.LoggingTransport import LoggingTransport
from trsbuts.UTSTransport.RetryTransport import RetryTransport


class UTSConnection:
	_instances_key = "trsbuts_connections"

	def __init__(
		self, company: str, use_test: bool, token: str, server: str, content_type: str, timeout: int
	):
		self.company = company
		self.use_test = use_test
		self._token = token
		self._server = server.rstrip("/")
		self._content_type = content_type or CONTENT_TYPE
		self._timeout = timeout
		self._transports: dict[bool, AbstractTransport] = {}

	# -- Singleton access -----------------------------------------------------------------------------
	@classmethod
	def get(cls, company: str | None = None, use_test: bool | None = None) -> "UTSConnection":
		company = company or frappe.defaults.get_user_default("Company")
		if not company:
			frappe.throw(_("ÜTS bağlantısı için şirket belirlenemedi."))
		settings = frappe.get_cached_doc(SETTINGS_DOCTYPE)
		if not cint(settings.enable):
			frappe.throw(_("ÜTS entegrasyonu etkin değil (TR UTS Integration Settings)."))
		if not frappe.db.exists(COMPANY_SETTINGS_DOCTYPE, company):
			frappe.throw(_("{0} şirketi için TR UTS Company Settings kaydı yok.").format(company))
		company_settings = frappe.get_cached_doc(COMPANY_SETTINGS_DOCTYPE, company)
		if use_test is None:
			use_test = bool(cint(company_settings.usetest))

		instances = request_cache(cls._instances_key)
		key = (company, use_test)
		if key not in instances:
			field = "testsystemtoken" if use_test else "systemtoken"
			token = get_decrypted_password(COMPANY_SETTINGS_DOCTYPE, company, field, raise_exception=False)
			if not token:
				frappe.throw(_("{0} için ÜTS sistem token'ı girilmemiş.").format(company))
			server = (
				(settings.testserver or TEST_SERVER) if use_test else (settings.server or PRODUCTION_SERVER)
			)
			instances[key] = cls(
				company=company,
				use_test=use_test,
				token=token,
				server=server,
				content_type=settings.contenttype,
				timeout=cint(settings.get("timeout")) or 60,
			)
		return instances[key]

	@classmethod
	def for_token(cls, company: str, use_test: bool, token: str) -> "UTSConnection":
		"""Unsaved token check from the company settings form (not cached)."""
		settings = frappe.get_cached_doc(SETTINGS_DOCTYPE)
		server = (settings.testserver or TEST_SERVER) if use_test else (settings.server or PRODUCTION_SERVER)
		return cls(
			company, use_test, token, server, settings.contenttype, cint(settings.get("timeout")) or 60
		)

	# -- Facade -------------------------------------------------------------------------------------
	def notify(self, path: str, payload: dict) -> UTSResponse:
		"""Movement / cancel notification. Not repeated after ÜTS answered (it may already be recorded)."""
		return self._post(path, payload, idempotent=False).raise_for_error()

	def query(self, path: str, payload: dict | None = None) -> UTSResponse:
		return self._post(path, payload or {}, idempotent=True).raise_for_error()

	def _post(self, path: str, payload: dict, idempotent: bool) -> UTSResponse:
		headers = {"utsToken": self._token, "Content-Type": self._content_type, "Accept": "application/json"}
		try:
			status, text = self._transport(idempotent).post(self._server + path, headers, payload)
		except Exception as e:
			raise UTSError(_("ÜTS'ye ulaşılamadı: {0}").format(e)) from e
		return UTSResponse.parse(status, text)

	def _transport(self, idempotent: bool) -> AbstractTransport:
		if idempotent not in self._transports:
			transport: AbstractTransport = RetryTransport(
				HttpTransport(self._timeout), attempts=3, retry_server_errors=idempotent
			)
			if cint(frappe.db.get_single_value(SETTINGS_DOCTYPE, "log_requests")):
				transport = LoggingTransport(transport, self.company, "Test" if self.use_test else "Gerçek")
			self._transports[idempotent] = transport
		return self._transports[idempotent]
