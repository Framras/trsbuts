"""Whitelisted endpoints used by the forms (buttons) and by other apps."""

import json

import frappe
from frappe import _
from frappe.utils import cint

from trsbuts.constants import COMPANY_SETTINGS_DOCTYPE, PENDING_INCOMING_DOCTYPE
from trsbuts.InquiringService import InquiringService
from trsbuts.PackageService import PackageService
from trsbuts.QueryCompanyService import QueryCompanyService
from trsbuts.SearchProductDefinitionService import SearchProductDefinitionService
from trsbuts.UTSConnection import UTSConnection
from trsbuts.UTSRepository import UTSRepository
from trsbuts.UTSResponse import UTSError


def _company_from(doc=None, company=None) -> str:
	if doc:
		doc = json.loads(doc) if isinstance(doc, str) else doc
		company = doc.get("company_name") or doc.get("company") or doc.get("name")
	return company or frappe.defaults.get_user_default("Company")


def _uts_call(fn, *args, **kwargs):
	try:
		return fn(*args, **kwargs)
	except UTSError as e:
		frappe.throw(str(e), title=_("ÜTS"))


# -- company settings ---------------------------------------------------------------------------------
@frappe.whitelist(methods=["POST"])
def test_integration(company: str, test: str = "real", token: str | None = None) -> str:
	"""Check a token with Firma Sorgulama on the company's own tax number."""
	frappe.only_for("System Manager")
	use_test = test == "test"
	if token and set(token) != {"*"}:
		connection = UTSConnection.for_token(company, use_test, token)
	else:
		connection = UTSConnection.get(company, use_test)
	tax_id = frappe.db.get_value("Company", company, "tax_id")
	if not tax_id:
		frappe.throw(_("Şirketin vergi numarası boş."))
	firms = _uts_call(QueryCompanyService(connection).firmasorgula, vrg=tax_id)
	if not firms:
		return _("Bağlantı başarılı, ancak {0} vergi numarasıyla ÜTS'de firma bulunamadı.").format(tax_id)
	return _("Bağlantı başarılı: {0}").format(
		", ".join(f"{f.get('UNV') or f.get('GAD')} ({f.get('KRN')})" for f in firms)
	)


@frappe.whitelist(methods=["POST"])
def fill_institution_no(doc=None, company: str | None = None):
	company = _company_from(doc, company)
	frappe.only_for("System Manager")
	tax_id = frappe.db.get_value("Company", company, "tax_id")
	firms = _uts_call(QueryCompanyService(company=company).active_branches, tax_id)
	if len(firms) == 1:
		frappe.db.set_value(COMPANY_SETTINGS_DOCTYPE, company, "uts_institution_no", firms[0].get("KRN"))
		return firms[0].get("KRN")
	_show_branches(firms)


def _show_branches(firms: list[dict]):
	if not firms:
		frappe.throw(_("Vergi numarası ÜTS'de kayıtlı değil."))
	frappe.msgprint(
		msg=[[f.get("KRN"), f.get("UNV") or f.get("GAD"), f.get("DRM")] for f in firms],
		title=_("Birden fazla aktif şube – kurum numarasını seçip girin"),
		as_table=True,
	)


# -- parties ------------------------------------------------------------------------------------------
@frappe.whitelist(methods=["POST"])
def lookup_party(doctype: str, name: str):
	if doctype not in ("Customer", "Supplier", "Lead"):
		frappe.throw(_("Desteklenmeyen belge türü"))
	doc = frappe.get_doc(doctype, name)
	doc.check_permission("write")
	tax_id = doc.get("tax_id")
	if not tax_id:
		frappe.throw(_("Önce vergi numarasını girin."))
	firms = _uts_call(QueryCompanyService().active_branches, tax_id)
	field = "tr_uts_organization_no" if doctype == "Lead" else "uts_institution_no"
	if len(firms) == 1:
		doc.db_set(field, str(firms[0].get("KRN")))
		return firms[0]
	_show_branches(firms)


# -- items and batches --------------------------------------------------------------------------------
@frappe.whitelist(methods=["POST"])
def fetch_item_product(item_code: str):
	item = frappe.get_doc("Item", item_code)
	item.check_permission("write")
	info = UTSRepository().item_info(item_code)
	if not info.product_number:
		frappe.throw(_("Ürün numarası (UNO) ya da GTIN/EAN barkodu yok."))
	result = _uts_call(SearchProductDefinitionService().urunsorgula, info.product_number)
	if str(result.get("sonuc")) != "1":
		frappe.throw(_("{0} ürün numarası ÜTS'de bulunamadı.").format(info.product_number))
	if result.get("urunTipi") == "SISTEM_ISLEM_PAKETI" and not item.uts_system_pack:
		item.db_set("uts_system_pack", 1)
	if not item.uts_tracked:
		item.db_set("uts_tracked", 1)
	return result


@frappe.whitelist(methods=["POST"])
def refresh_batch(batch: str):
	"""Tekil ürün, bildirim, askıdaki ve sistem dışına çıkan kayıtlarını Batch tablolarına getir."""
	b = frappe.get_doc("Batch", batch)
	b.check_permission("write")
	repo = UTSRepository()
	uno = repo.item_info(b.item).product_number
	lno = repo.lot_number(b.name)
	if not uno:
		frappe.throw(_("{0} için ÜTS ürün numarası yok.").format(b.item))
	q = InquiringService()
	unit = _uts_call(q.tekil_urun, uno, lno=lno)
	tables = {
		"individual_product": [unit] if isinstance(unit, dict) else (unit or []),
		"notification": list(_uts_call(lambda: list(q.bildirimler(uno=uno, lno=lno)))),
		"pending_individual_product": list(_uts_call(lambda: list(q.askidakiler(uno=uno, lno=lno)))),
		"individual_product_out_of_the_system": list(
			_uts_call(lambda: list(q.sistem_disina_cikan(uno=uno, lno=lno)))
		),
	}
	for field, rows in tables.items():
		b.set(field, [])
		meta = frappe.get_meta(b.meta.get_field(field).options)
		for row in rows:
			b.append(field, {k.lower(): v for k, v in row.items() if meta.has_field(k.lower())})
	b.flags.ignore_links = True
	b.flags.ignore_validate_update_after_submit = True
	b.save()
	return {k: len(v) for k, v in tables.items()}


# -- pending incoming (alma / geri çekme alma bekleyenler) ------------------------------------------------
@frappe.whitelist(methods=["POST"])
def sync_pending_incoming(doc=None, company: str | None = None) -> int:
	company = _company_from(doc, company)
	q = InquiringService(company=company)
	frappe.db.delete(PENDING_INCOMING_DOCTYPE, {"company": company})
	meta = frappe.get_meta(PENDING_INCOMING_DOCTYPE)
	count = 0
	for kind, iterator in (
		("Verme", q.kabul_edilecekler()),
		("Geri Çekme Verme", q.kabul_edilecek_geri_cekilmisler()),
	):
		for row in _uts_call(lambda it=iterator: list(it)):
			values = {k.lower(): v for k, v in row.items() if meta.has_field(k.lower())}
			if not values.get("bid") or frappe.db.exists(PENDING_INCOMING_DOCTYPE, values["bid"]):
				continue
			d = frappe.get_doc(
				{"doctype": PENDING_INCOMING_DOCTYPE, "notification_kind": kind, "company": company, **values}
			)
			d.flags.ignore_links = True
			d.insert(ignore_permissions=True)
			count += 1
	return count


@frappe.whitelist(methods=["POST"])
def decline_incoming(name: str):
	"""Almak İstemiyorum olarak işaretle (3.4.15)."""
	d = frappe.get_doc(PENDING_INCOMING_DOCTYPE, name)
	d.check_permission("write")
	_uts_call(InquiringService(company=d.get("company")).almak_istemiyorum, d.bid)
	frappe.delete_doc(PENDING_INCOMING_DOCTYPE, name, ignore_permissions=True)


@frappe.whitelist(methods=["POST"])
def sync_declined_lists(doc=None, company: str | None = None) -> dict:
	company = _company_from(doc, company)
	q = InquiringService(company=company)
	result = {}
	for doctype, iterator in (
		("TR UTS Declined Outgoing Delivery Notification", q.alinmak_istenmeyen_vermelerim()),
		("TR UTS Incoming Notifications Declined", q.almak_istemedigim_vermeler()),
	):
		rows = _uts_call(lambda it=iterator: list(it))
		frappe.db.delete(doctype)
		meta = frappe.get_meta(doctype)
		for row in rows:
			values = {k.lower(): v for k, v in row.items() if meta.has_field(k.lower())}
			if not values.get("bid") or frappe.db.exists(doctype, values["bid"]):
				continue
			d = frappe.get_doc({"doctype": doctype, **values})
			d.flags.ignore_links = True
			d.insert(ignore_permissions=True)
		result[doctype] = len(rows)
	return result


# -- generic access for other apps / power users ----------------------------------------------------------
QUERY_METHODS = {
	"tekil_urun",
	"tekil_urun_essiz_kimlik",
	"uretici_tekil_urunler",
	"sistem_disina_cikan",
	"askidakiler",
	"bildirimler",
	"kabul_edilecekler",
	"kabul_edilecek_tekil_urun",
	"kabul_edilecek_geri_cekilmisler",
	"tekil_urun_kaynagi",
	"piyasaya_arz_bilgisi",
	"bildirim_detay",
	"ayrintili_tekil_urun",
	"ayrintili_bildirim",
	"eksik_almalar",
}


@frappe.whitelist()
def query(method: str, company: str | None = None, criteria: str | dict | None = None):
	"""Run any ÜTS query service (spec 3.4) by name, e.g. method='bildirim_detay', criteria={'bid': '...'}."""
	frappe.only_for(("System Manager", "Stock Manager"))
	if method not in QUERY_METHODS:
		frappe.throw(_("Bilinmeyen sorgu: {0}").format(method))
	criteria = json.loads(criteria) if isinstance(criteria, str) else (criteria or {})
	result = _uts_call(getattr(InquiringService(company=company), method), **criteria)
	return (
		list(result) if hasattr(result, "__iter__") and not isinstance(result, dict | list | str) else result
	)


PACKAGE_METHODS = {"ekle", "sil", "getir", "gelen_paket_okundu", "gelen_paket_getir", "gelen_paketler"}


@frappe.whitelist(methods=["POST"])
def package(method: str, company: str | None = None, args: str | dict | None = None):
	"""Paket (PTS) servisleri (spec 3.5)."""
	frappe.only_for(("System Manager", "Stock Manager"))
	if method not in PACKAGE_METHODS:
		frappe.throw(_("Bilinmeyen paket işlemi: {0}").format(method))
	args = json.loads(args) if isinstance(args, str) else (args or {})
	return _uts_call(getattr(PackageService(company=company), method), **args)


@frappe.whitelist()
def find_company(
	vrg: str | None = None, krn: str | None = None, unv: str | None = None, mrs: str | None = None
):
	return _uts_call(QueryCompanyService().firmasorgula, vrg=vrg, krn=cint(krn) or None, unv=unv, mrs=mrs)
