"""Facade for 3.6 Firma Sorgulama Servisi."""

from trsbuts.UTSConnection import UTSConnection


class QueryCompanyService:
	path = "/UTS/rest/kurum/firmaSorgula"

	def __init__(self, connection: UTSConnection | None = None, company: str | None = None):
		self._connection = connection or UTSConnection.get(company)

	def firmasorgula(self, mrs=None, vrg=None, unv=None, krn=None, cky=None) -> list[dict]:
		criteria = {"MRS": mrs, "VRG": vrg, "UNV": unv, "KRN": int(krn) if krn else None, "CKY": cky}
		criteria = {k: v for k, v in criteria.items() if v not in (None, "")}
		if not criteria:
			return []
		result = self._connection.query(self.path, criteria).result
		if isinstance(result, dict):
			result = [result]
		return result or []

	def active_branches(self, vrg: str) -> list[dict]:
		return [f for f in self.firmasorgula(vrg=vrg) if (f.get("DRM") or "AKTIF") == "AKTIF"]
