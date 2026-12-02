"""Facade for 3.7 Ürün Sorgulama and 3.8 Bütün Ürünleri Sorgulama servisleri."""

from frappe.utils import getdate

from trsbuts.UTSConnection import UTSConnection


class SearchProductDefinitionService:
	root = "/UTS/rest/tibbiCihaz"

	def __init__(self, connection: UTSConnection | None = None, company: str | None = None):
		self._connection = connection or UTSConnection.get(company)

	def urunsorgula(self, uno: str) -> dict:
		return self._connection.query(f"{self.root}/urunSorgula", {"UNO": uno}).result or {}

	def is_registered(self, uno: str) -> bool:
		"""sonuc: 1 = ürün bulundu, 0 = bulunamadı."""
		result = self.urunsorgula(uno)
		return isinstance(result, dict) and str(result.get("sonuc")) == "1"

	def butunurunlerisorgula(self, page_size: int = 250, page_index: int = 0, start=None, end=None) -> dict:
		payload = {"sayfaBuyuklugu": min(max(page_size, 1), 250), "sayfaIndeksi": page_index}
		if start:
			payload["baslangicTarihi"] = getdate(start).strftime("%d/%m/%Y")
		if end:
			payload["bitisTarihi"] = getdate(end).strftime("%d/%m/%Y")
		return self._connection.query(f"{self.root}/tibbiCihazSorgula", payload).result
