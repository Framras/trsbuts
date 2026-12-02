"""Facade between ERPNext documents and TR UTS Movement documents."""

import frappe
from frappe import _

from trsbuts.constants import MOVEMENT_DOCTYPE, MovementStatus
from trsbuts.UTSDocumentAdapter.UTSAdapterFactory import adapter_for
from trsbuts.UTSMovementCoR.chains import chain_for
from trsbuts.UTSMovementCoR.MovementContext import MovementContext, MovementPlan
from trsbuts.UTSNotificationFactory import UTSNotificationFactory
from trsbuts.UTSPartyCoR.PartyProfileHandlers import resolve_party_profile
from trsbuts.UTSRepository import UTSRepository


class UTSMovementService:
	def __init__(self, repository: UTSRepository | None = None):
		self.repo = repository or UTSRepository()

	# -- planning -----------------------------------------------------------------------------------
	def plans_for(self, doc) -> list[MovementPlan]:
		if not self.repo.integration_enabled():
			return []
		adapter = adapter_for(doc, self.repo)
		if not adapter or adapter.skipped():
			return []
		company = self.repo.company_profile(adapter.company)
		if not company or not company.automation:
			return []
		chain = chain_for(adapter)
		if not chain or not self._has_tracked_lines(adapter):
			return []
		ctx = MovementContext(adapter=adapter, company=company, repo=self.repo)
		if adapter.party_type and adapter.party:
			ctx.party_type = adapter.party_type
			ctx.party = self.repo.party(adapter.party_type, adapter.party)
			country = self.repo.address_country(
				getattr(adapter, "party_address", lambda: None)()
			) or ctx.party.get("country")
			ctx.profile = resolve_party_profile(adapter.party_type, ctx.party, country)
		return [p for p in chain.handle(ctx) if p.rows]

	@staticmethod
	def _has_tracked_lines(adapter) -> bool:
		if adapter.doc.doctype == "Asset":
			return bool(adapter.lines())
		return any(adapter.repo.item_info(r.item_code).tracked for r in adapter.doc.get("items") or [])

	# -- create / cancel ----------------------------------------------------------------------------
	def create_for(self, doc) -> list[str]:
		names = []
		for plan in self.plans_for(doc):
			movement = self.build_movement(plan)
			movement.insert(ignore_permissions=True)
			strategy = UTSNotificationFactory.create(plan.movement_type)
			if plan.draft or strategy.requires_manual_data:
				frappe.msgprint(
					_("ÜTS {0} bildirimi taslak olarak oluşturuldu: {1}. {2}").format(
						plan.movement_type,
						frappe.utils.get_link_to_form(MOVEMENT_DOCTYPE, movement.name),
						plan.note,
					),
					alert=True,
				)
			else:
				movement.submit()
			names.append(movement.name)
		return names

	@staticmethod
	def build_movement(plan: MovementPlan):
		movement = frappe.new_doc(MOVEMENT_DOCTYPE)
		movement.update(plan.header)
		movement.movement_type = plan.movement_type
		movement.status = MovementStatus.DRAFT
		for row in plan.rows:
			movement.append("items", row)
		return movement

	def cancel_for(self, doc) -> None:
		"""Cancel (in ÜTS) every movement created for an ERPNext document that is being cancelled."""
		for name in self.repo.movements_for(doc.doctype, doc.name, docstatus=1):
			movement = frappe.get_doc(MOVEMENT_DOCTYPE, name)
			movement.flags.ignore_links = True
			movement.cancel()
		for name in self.repo.movements_for(doc.doctype, doc.name, docstatus=0):
			frappe.delete_doc(MOVEMENT_DOCTYPE, name, ignore_permissions=True)
