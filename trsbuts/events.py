"""doc_events entry points (hooks.py)."""

import frappe
from frappe import _

from trsbuts.UTSMovementService import UTSMovementService


def on_submit(doc, method=None):
	UTSMovementService().create_for(doc)


def before_cancel(doc, method=None):
	UTSMovementService().cancel_for(doc)


def validate_party(doc, method=None):
	"""Keep the ÜTS institution number numeric; a registered profile needs one."""
	from trsbuts.constants import PartyProfile

	no = (str(doc.get("uts_institution_no") or "")).strip()
	if no and not no.isdigit():
		frappe.throw(_("ÜTS kurum numarası yalnız rakamlardan oluşmalıdır."))
	if doc.get("uts_party_profile") in (PartyProfile.REGISTERED, PartyProfile.COSMETIC) and not no:
		frappe.throw(_("'{0}' profili için ÜTS kurum numarası zorunludur.").format(doc.uts_party_profile))


def validate_outgoing(doc, method=None):
	"""Delivery Note / Sales Invoice: export needs the customs declaration number before submit."""
	from trsbuts.constants import PartyProfile

	if doc.get("uts_skip") or (doc.doctype == "Sales Invoice" and not doc.get("update_stock")):
		return
	if not doc.get("customer"):
		return
	profile = frappe.db.get_value("Customer", doc.customer, "uts_party_profile")
	if profile == PartyProfile.FOREIGN and not doc.get("uts_customs_declaration_no") and _has_tracked(doc):
		frappe.msgprint(_("İhracat ÜTS bildirimi için Gümrük Beyanname No (GBN) gerekir."), alert=True)


def _has_tracked(doc) -> bool:
	from trsbuts.UTSRepository import UTSRepository

	repo = UTSRepository()
	return any(repo.item_info(r.item_code).tracked for r in doc.get("items") or [])
