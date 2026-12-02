"""Returns: answer the notification the original document made (Repository lookup), else use the profile."""

from collections import defaultdict

from trsbuts.constants import MovementType, PartyProfile
from trsbuts.UTSMovementCoR.AbstractMovementHandler import AbstractMovementHandler

# original outgoing notification → notification that takes the unit back
SALES_RETURN = {
	MovementType.VERME: MovementType.ALMA,
	MovementType.KOZMETIK_FIRMAYA_VERME: MovementType.ALMA,
	MovementType.GERI_CEKME_VERME: MovementType.GERI_CEKME_ALMA,
	MovementType.TANIMSIZ_YERE_VERME: MovementType.TANIMSIZ_YERDEN_IADE_ALMA,
	MovementType.TUKETICIYE_VERME: MovementType.TUKETICIDEN_IADE_ALMA,
}
# original incoming notification → notification that sends the unit back
PURCHASE_RETURN = {
	MovementType.ITHALAT: MovementType.MAHRECINE_IADE_ETME,
	MovementType.ITHALAT_YETKILI_BAYI: MovementType.MAHRECINE_IADE_ETME,
	MovementType.ALMA: MovementType.VERME,
}
# notifications where the reference (UTI / TID) is the id of our original notification
REFERENCES_ORIGINAL = {MovementType.TANIMSIZ_YERDEN_IADE_ALMA, MovementType.TUKETICIDEN_IADE_ALMA}
# notifications where the reference (VBI / GVI) is the id of the counterparty's notification to us
REFERENCES_INCOMING = {MovementType.ALMA: "Verme", MovementType.GERI_CEKME_ALMA: "Geri Çekme Verme"}


def _key(row) -> tuple:
	return (row.get("item_code"), row.get("batch_no") or None, row.get("serial_no") or None)


class OriginalMovementReturnHandler(AbstractMovementHandler):
	def __init__(self, mapping: dict[str, str]):
		self._mapping = mapping

	def _handle(self, ctx):
		original = ctx.doc.get("return_against")
		if not original:
			return None
		original_doctype = ctx.doc.doctype
		sent = ctx.repo.original_rows(original_doctype, original)
		if not sent:
			return None
		by_key = defaultdict(list)
		for r in sent:
			by_key[_key(r)].append(r)
		groups: dict[str, list[dict]] = defaultdict(list)
		for line in ctx.adapter.lines():
			row = line.as_movement_row()
			matches = by_key.get(_key(row))
			if not matches:
				continue
			first = matches[0]
			original_type = ctx.repo.movement_type(first["parent"])
			target = self._mapping.get(original_type)
			if not target:
				continue
			if target in REFERENCES_ORIGINAL:
				row["ref_bid"] = first["uts_bid"]
			groups[target].append(row)
		if not groups:
			return None
		return [self._plan_for(ctx, target, rows) for target, rows in groups.items()]

	def _plan_for(self, ctx, target, rows):
		header = {"document_no": ctx.adapter.document_no()}
		if target in (MovementType.ALMA, MovementType.GERI_CEKME_ALMA, MovementType.VERME):
			header["institution_no"] = ctx.party_institution_no
		if target == MovementType.MAHRECINE_IADE_ETME:
			header["customs_declaration_no"] = ctx.doc.get("uts_customs_declaration_no")
		if target in REFERENCES_INCOMING:
			for row in rows:
				row["ref_bid"] = ctx.repo.pending_incoming_bid(
					REFERENCES_INCOMING[target],
					ctx.party_institution_no,
					row.get("uno"),
					row.get("lno"),
					row.get("sno"),
				)
		# GVI is mandatory for Geri Çekme Alma: without it the user completes the draft.
		draft = target == MovementType.GERI_CEKME_ALMA and any(not r.get("ref_bid") for r in rows)
		return self.plan(ctx, target, rows=rows, draft=draft, **header)


class ProfileSalesReturnHandler(AbstractMovementHandler):
	"""No original notification found: registered customers sent a Verme back → we answer with Alma."""

	def _handle(self, ctx):
		if ctx.profile in (PartyProfile.REGISTERED, PartyProfile.COSMETIC):
			rows = [l.as_movement_row() for l in ctx.adapter.lines()]
			for row in rows:
				row["ref_bid"] = ctx.repo.pending_incoming_bid(
					"Verme", ctx.party_institution_no, row.get("uno"), row.get("lno"), row.get("sno")
				)
			return [self.plan(ctx, MovementType.ALMA, rows=rows, institution_no=ctx.party_institution_no)]
		target = {
			PartyProfile.CONSUMER: MovementType.TUKETICIDEN_IADE_ALMA,
			PartyProfile.UNREGISTERED: MovementType.TANIMSIZ_YERDEN_IADE_ALMA,
		}.get(ctx.profile)
		if not target:
			return []
		return [
			self.plan(
				ctx, target, draft=True, note="İade alınan ilk bildirimin numarası (UTI/TID) girilmeli."
			)
		]


class ProfilePurchaseReturnHandler(AbstractMovementHandler):
	def _handle(self, ctx):
		if ctx.profile == PartyProfile.FOREIGN:
			return [
				self.plan(
					ctx,
					MovementType.MAHRECINE_IADE_ETME,
					customs_declaration_no=ctx.doc.get("uts_customs_declaration_no"),
				)
			]
		if ctx.profile == PartyProfile.REGISTERED:
			return [
				self.plan(
					ctx,
					MovementType.VERME,
					institution_no=ctx.party_institution_no,
					document_no=ctx.adapter.document_no(),
				)
			]
		return []
