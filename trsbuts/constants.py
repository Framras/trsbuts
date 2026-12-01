"""ÜTS constants taken from 'Takip ve İzleme Web Servis Tanımları Dokümanı' rev. 1.1.02 (06.03.2025).

The Turkish labels are stored as Select values in the doctypes, so they must stay in sync with the
doctype JSON files (tests check this).
"""

SPEC_REVISION = "1.1.02"
SPEC_UTS_VERSION = "10.24.x"
CHECKED_UTS_VERSION = "10.39.7"

PRODUCTION_SERVER = "https://utsuygulama.saglik.gov.tr"
TEST_SERVER = "https://utstest.saglik.gov.tr"
CONTENT_TYPE = "application/json"

NOTIFICATION_ROOT = "/UTS/uh/rest/bildirim"
TURKIYE_CODE = "052"

SETTINGS_DOCTYPE = "TR UTS Integration Settings"
COMPANY_SETTINGS_DOCTYPE = "TR UTS Company Settings"
MOVEMENT_DOCTYPE = "TR UTS Movement"
MOVEMENT_ITEM_DOCTYPE = "TR UTS Movement Item"
REQUEST_LOG_DOCTYPE = "TR UTS Request Log"
COUNTRY_DOCTYPE = "TR UTS Country"
SERVICE_CONTRACT_DOCTYPE = "TR UTS Service Contract"
PENDING_INCOMING_DOCTYPE = "TR UTS Individual Product to be Accepted"


class MovementType:
	"""Hareket bildirimi türleri (Select values of TR UTS Movement.movement_type)."""

	URETIM = "Üretim"
	ITHALAT = "İthalat"
	ITHALAT_YETKILI_BAYI = "Yetkili Bayi ile İthalat"
	VERME = "Verme"
	KOZMETIK_FIRMAYA_VERME = "Kozmetik Firmaya Verme"
	ALMA = "Alma"
	TANIMSIZ_YERE_VERME = "ÜTS'de Tanımsız Yere Verme"
	TANIMSIZ_YERDEN_IADE_ALMA = "ÜTS'de Tanımsız Yerden İade Alma"
	KULLANIM = "Kullanım"
	TUKETICIYE_VERME = "Tüketiciye Verme"
	TUKETICIDEN_IADE_ALMA = "Tüketiciden İade Alma"
	GECICI_KULLANIMA_VERME = "Geçici Kullanıma Verme"
	KULLANIMDAN_ALMA = "Kullanımdan Alma"
	YENIDEN_ISLEME = "Yeniden İşleme"
	IHRACAT = "İhracat"
	MAHRECINE_IADE_ETME = "Mahrecine İade Etme"
	HEK_ZAYIAT = "HEK / Zayiat"
	GERI_CEKME_VERME = "Geri Çekme Verme"
	GERI_CEKME_ALMA = "Geri Çekme Alma"
	ISLAH_DUZELTICI_FAALIYET = "Islah / Düzeltici Faaliyet"
	IMHA_BERTARAF = "İmha / Bertaraf"
	HASTANIN_VUCUDUNDAN_CIKARMA = "Hastanın Vücudundan Çıkarma"
	ENVANTER = "Envanter"
	TUKETIM = "Tüketim"
	HIZMET_SUNUM = "Hizmet Sunum"

	@classmethod
	def all(cls) -> list[str]:
		return [v for k, v in vars(cls).items() if k.isupper()]


# Hareket türleri that a Stock Entry can carry (custom field Stock Entry.uts_movement_type).
STOCK_ENTRY_MOVEMENT_TYPES = [
	MovementType.HEK_ZAYIAT,
	MovementType.IMHA_BERTARAF,
	MovementType.YENIDEN_ISLEME,
	MovementType.ISLAH_DUZELTICI_FAALIYET,
	MovementType.TUKETIM,
	MovementType.KULLANIM,
	MovementType.GECICI_KULLANIMA_VERME,
	MovementType.KULLANIMDAN_ALMA,
	MovementType.HASTANIN_VUCUDUNDAN_CIKARMA,
	MovementType.GERI_CEKME_VERME,
]


class RowStatus:
	PENDING = "Bekliyor"
	SENT = "Gönderildi"
	FAILED = "Hata"
	CANCELLED = "İptal Edildi"


class MovementStatus:
	DRAFT = "Taslak"
	QUEUED = "Kuyrukta"
	SENT = "Gönderildi"
	PARTIAL = "Kısmen Gönderildi"
	FAILED = "Hata"
	CANCELLED = "İptal Edildi"


class PartyProfile:
	"""ÜTS profile of a Customer/Supplier (custom field uts_party_profile)."""

	REGISTERED = "ÜTS'de Kayıtlı Kurum"
	UNREGISTERED = "ÜTS'de Kayıtlı Olmayan Yer"
	COSMETIC = "Kozmetik Firma"
	CONSUMER = "Tüketici"
	FOREIGN = "Yurt Dışı"

	@classmethod
	def all(cls) -> list[str]:
		return [v for k, v in vars(cls).items() if k.isupper()]


# GRK – İmha / Bertaraf gerekçeleri
DESTRUCTION_REASONS = [
	"KURUM_KARARI",
	"GONULLU_GERI_CEKME",
	"SON_KULLANMA_TARIHI_GECMIS",
	"SAHTE_KACAK",
	"TASIMA_VE_SAKLAMA_KOSULLARI_BOZULMUS",
	"HASTANIN_VUCUDUNDAN_CIKARILMIS",
	"DIGER",
]
# GRK – Hastanın vücudundan çıkarma gerekçeleri
REMOVAL_REASONS = ["DOKU_UYUMSUZLUGU", "GERI_CAGIRMA", "KULLANIM_OMRUNU_DOLDURMASI", "REVIZYON", "DIGER"]
# TUR – HEK / Zayiat türleri
HEK_TYPES = ["HEK", "DOGAL_AFET", "YANGIN", "CALINMA", "STOK_DUZELTME", "DIGER"]
# TUR – Kişi kimlik bilgisi açıklama türleri
IDENTITY_TYPES = [
	"TC_KIMLIK_NUMARASI_VAR",
	"YABANCI_KIMLIK_NUMARASI_VAR",
	"PASAPORT_NUMARASI_VAR",
	"YUPASS_NUMARASI_VAR",
	"KIMLIGI_BELIRSIZ",
	"DIGER",
]
OTHER = "DIGER"

# Barcode types accepted as ÜTS product number (UNO) when Item.uts_product_number is empty.
PRODUCT_NUMBER_BARCODE_TYPES = ("GTIN", "GTIN-14", "EAN", "EAN-13", "GS1", "EAN-8", "UPC-A", "UPC")
