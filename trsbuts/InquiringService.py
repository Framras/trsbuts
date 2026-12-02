"""Facade for ÜTS sorgulama servisleri (spec 3.4). Offset queries return lazy iterators."""

from trsbuts.UTSConnection import UTSConnection
from trsbuts.UTSOffsetIterator import UTSOffsetIterator

ROOT = "/UTS/uh/rest"


class InquiringService:
	def __init__(self, connection: UTSConnection | None = None, company: str | None = None):
		self._connection = connection or UTSConnection.get(company)

	@staticmethod
	def _criteria(**kwargs) -> dict:
		return {k.upper(): v for k, v in kwargs.items() if v not in (None, "")}

	# 3.4.1 Tekil Ürün Sorgula
	def tekil_urun(self, uno: str, lno: str | None = None, sno: str | None = None):
		return self._connection.query(
			f"{ROOT}/tekilUrun/sorgula", self._criteria(uno=uno, lno=lno, sno=sno)
		).result

	def tekil_urun_essiz_kimlik(self, udi: str):
		return self._connection.query(f"{ROOT}/tekilUrun/sorgula/essizKimlik", {"UDI": udi}).result

	# 3.4.2 Üretici/İthalatçı Tekil Ürün Sorgula
	def uretici_tekil_urunler(self, uno=None, lno=None, sno=None) -> UTSOffsetIterator:
		return UTSOffsetIterator(
			self._connection,
			f"{ROOT}/tekilUrun/uretici/sorgula/offset",
			self._criteria(uno=uno, lno=lno, sno=sno),
		)

	# 3.4.3 Üretici/İthalatçı Sistemin Dışına Çıkmış Tekil Ürün Sorgula
	def sistem_disina_cikan(self, uno=None, lno=None, sno=None) -> UTSOffsetIterator:
		return UTSOffsetIterator(
			self._connection,
			f"{ROOT}/bildirim/ureticiIthalatci/tekilUrun/sistemDisinaCikan/sorgula/offset",
			self._criteria(uno=uno, lno=lno, sno=sno),
		)

	# 3.4.4 Askıdaki Tekil Ürün Sorgula (verme yapılmış, alma yapılmamış)
	def askidakiler(self, kun=None, uno=None, lno=None, sno=None, bno=None) -> UTSOffsetIterator:
		return UTSOffsetIterator(
			self._connection,
			f"{ROOT}/bildirim/verme/askidakiler/offset",
			self._criteria(kun=kun, uno=uno, lno=lno, sno=sno, bno=bno),
		)

	# 3.4.5 Bildirim Sorgula
	def bildirimler(self, uno=None, lno=None, sno=None) -> UTSOffsetIterator:
		return UTSOffsetIterator(
			self._connection, f"{ROOT}/bildirim/sorgula/offset", self._criteria(uno=uno, lno=lno, sno=sno)
		)

	# 3.4.6 Kabul Edilecek Tekil Ürün Sorgula
	def kabul_edilecekler(self, gkk=None, bno=None, uno=None, bid=None, aim=None) -> UTSOffsetIterator:
		return UTSOffsetIterator(
			self._connection,
			f"{ROOT}/bildirim/alma/bekleyenler/sorgula/offset",
			self._criteria(gkk=gkk, bno=bno, uno=uno, bid=bid, aim=aim),
		)

	# 3.4.7 Tekil Ürün Bilgileri ile Kabul Edilecek Tekil Ürün Sorgula
	def kabul_edilecek_tekil_urun(self, uno, lno=None, sno=None) -> UTSOffsetIterator:
		return UTSOffsetIterator(
			self._connection,
			f"{ROOT}/bildirim/alma/bekleyenler/sorgula/tekilUrun/offset",
			self._criteria(uno=uno, lno=lno, sno=sno),
		)

	# 3.4.8 Kabul Edilecek Geri Çekilmiş Tekil Ürün Sorgula
	def kabul_edilecek_geri_cekilmisler(
		self, gkk=None, bno=None, uno=None, bid=None, aim=None
	) -> UTSOffsetIterator:
		return UTSOffsetIterator(
			self._connection,
			f"{ROOT}/bildirim/geriCekmeAlma/bekleyenler/offset",
			self._criteria(gkk=gkk, bno=bno, uno=uno, bid=bid, aim=aim),
		)

	# 3.4.9 Tekil Ürünün Kaynağını Sorgula
	def tekil_urun_kaynagi(self, uno: str, sno: str):
		return self._connection.query(f"{ROOT}/tekilUrun/kaynak/sorgula", {"UNO": uno, "SNO": sno}).result

	# 3.4.10 Piyasaya Arz Bilgileri Sorgula
	def piyasaya_arz_bilgisi(self, pab: str, urt: int):
		return self._connection.query(
			f"{ROOT}/piyasayaArzBilgisi/sorgula", {"PAB": pab, "URT": int(urt)}
		).result

	# 3.4.11 Bildirim ve Tekil Ürün Detay Sorgula
	def bildirim_detay(self, bid: str):
		return self._connection.query(f"{ROOT}/bildirim/detay/sorgula", {"BID": bid}).result

	# 3.4.12 Ayrıntılı Tekil Ürün Sorgulama (SAY: page index from 0, ADT max 250)
	def ayrintili_tekil_urun(self, page: int = 0, page_size: int = 250, **criteria):
		payload = self._criteria(**criteria) | {"ADT": min(page_size, 250), "SAY": page}
		return self._connection.query("/UTS/rest/ayrintiliTekilUrun/sorgula", payload).result

	# 3.4.13 Ayrıntılı Bildirim Sorgulama (deneysel servis)
	def ayrintili_bildirim(self, page: int = 0, page_size: int = 250, **criteria):
		payload = self._criteria(**criteria) | {"ADT": min(page_size, 250), "SAY": page}
		return self._connection.query(f"{ROOT}/ayrintiliBildirim/sorgula", payload).result

	# 3.4.14 Eksik alma bildirimleri
	def eksik_almalar(self) -> UTSOffsetIterator:
		return UTSOffsetIterator(self._connection, f"{ROOT}/bildirim/verme/eksikAlma/sorgula/offset")

	def eksik_alma_goruldu(self, bid: str, seen: bool = True):
		return self._connection.query(
			f"{ROOT}/bildirim/verme/eksikAlma/gorulmeDurumunuGuncelle",
			{"BID": bid, "GDR": "GORULDU" if seen else "GORULMEDI"},
		).result

	# 3.4.15-3.4.18 Almak istemiyorum
	def almak_istemiyorum(self, bid: str):
		return self._connection.notify(
			f"{ROOT}/almakIstemiyorum/almakIstemiyorumOlarakIsaretle", {"BID": bid}
		).result

	def almak_istiyorum(self, bid: str):
		return self._connection.notify(
			f"{ROOT}/almakIstemiyorum/almakIstiyorumOlarakIsaretle", {"BID": bid}
		).result

	def alinmak_istenmeyen_vermelerim(self, kno=None) -> UTSOffsetIterator:
		return UTSOffsetIterator(
			self._connection,
			f"{ROOT}/almakIstemiyorum/sorgula/alinmakIstenmeyenVermeBildirimlerim",
			self._criteria(kno=kno),
		)

	def almak_istemedigim_vermeler(self, kno=None) -> UTSOffsetIterator:
		return UTSOffsetIterator(
			self._connection,
			f"{ROOT}/almakIstemiyorum/sorgula/almakIstemedigimVermeBildirimlerim",
			self._criteria(kno=kno),
		)
