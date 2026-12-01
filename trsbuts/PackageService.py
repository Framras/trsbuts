"""Facade for 3.5 Paket (PTS) servisleri: palet / kargo / shrink packages of single units."""

from trsbuts.UTSConnection import UTSConnection

ROOT = "/UTS/uh/rest/pts"
PACKAGE_TYPES = {"P": "Palet", "C": "Kargo", "S": "Shrink"}


class PackageService:
	def __init__(self, connection: UTSConnection | None = None, company: str | None = None):
		self._connection = connection or UTSConnection.get(company)

	def ekle(
		self,
		pno: str,
		kno: int,
		tip: str | None = None,
		units: list[dict] | None = None,
		packages: list[dict] | None = None,
		okn: int | None = None,
	):
		payload = {
			"PNO": pno,
			"KNO": int(kno),
			"TIP": tip,
			"TUL": units or None,
			"PLI": packages or None,
			"OKN": okn,
		}
		return self._connection.notify(f"{ROOT}/paket/ekle", {k: v for k, v in payload.items() if v}).result

	def sil(self, pno: str):
		return self._connection.notify(f"{ROOT}/paket/sil", {"PNO": pno}).result

	def getir(self, pno: str):
		return self._connection.query(f"{ROOT}/paket/getir", {"PNO": pno}).result

	def gelen_paket_okundu(self, pno: str, kno: int):
		return self._connection.notify(f"{ROOT}/gelenPaket/oku", {"PNO": pno, "KNO": int(kno)}).result

	def gelen_paket_getir(self, pno: str, kno: int):
		return self._connection.query(f"{ROOT}/gelenPaket/getir", {"PNO": pno, "KNO": int(kno)}).result

	def gelen_paketler(self, ekt=None, ebt=None, okb=None, kno=None):
		payload = {"EKT": ekt, "EBT": ebt, "OKB": okb, "KNO": int(kno) if kno else None}
		return self._connection.query(
			f"{ROOT}/gelenPaket/sorgula", {k: v for k, v in payload.items() if v}
		).result
