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


def validate_before_submit(doc, method=None):
	"""On submit, build every ÜTS payload the document will produce and stop before stock is posted
	when a field is missing (GBN for export, institution numbers, origin country, production date …)."""
	if getattr(doc, "_action", None) != "submit":
		return
	from trsbuts.UTSNotificationFactory import UTSNotificationFactory
	from trsbuts.UTSNotificationStrategy.AbstractNotification import UTSPayloadError

	service = UTSMovementService()
	problems = []
	for plan in service.plans_for(doc):
		strategy = UTSNotificationFactory.create(plan.movement_type)
		if plan.draft or strategy.requires_manual_data:
			continue
		movement = service.build_movement(plan)
		for row in movement.items:
			try:
				strategy.build(movement, row)
			except UTSPayloadError as e:
				problems.append(_("{0} – {1}: {2}").format(plan.movement_type, row.item_code, e))
	if problems:
		frappe.throw("<br>".join(problems), title=_("ÜTS bildirimi için eksik bilgi"))
