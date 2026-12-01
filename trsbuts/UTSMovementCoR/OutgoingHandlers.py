"""Delivery Note / Sales Invoice (update stock) – units leave our stock."""

from frappe.utils import cint

from trsbuts.constants import MovementType, PartyProfile
from trsbuts.UTSMovementCoR.AbstractMovementHandler import AbstractMovementHandler


class RecallDeliveryHandler(AbstractMovementHandler):
	"""Kılavuz md. 18: recalled units move only with Geri Çekme Verme."""

	def _handle(self, ctx):
		if not cint(ctx.doc.get("uts_recall")):
			return None
		return [
			self.plan(
				ctx,
				MovementType.GERI_CEKME_VERME,
				institution_no=ctx.party_institution_no,
				document_no=ctx.adapter.document_no(),
			)
		]


class ExportHandler(AbstractMovementHandler):
	def _handle(self, ctx):
		if ctx.profile != PartyProfile.FOREIGN:
			return None
		return [
			self.plan(
				ctx, MovementType.IHRACAT, customs_declaration_no=ctx.doc.get("uts_customs_declaration_no")
			)
		]


class ConsumerDeliveryHandler(AbstractMovementHandler):
	"""Tüketiciye verme: KUN is the selling institution (our own ÜTS number)."""

	def _handle(self, ctx):
		if ctx.profile != PartyProfile.CONSUMER:
			return None
		first, _, last = (ctx.doc.get("customer_name") or "").rpartition(" ")
		return [
			self.plan(
				ctx,
				MovementType.TUKETICIYE_VERME,
				institution_no=ctx.company.institution_no,
				first_name=first or None,
				last_name=last or None,
				free_sample=ctx.doc.get("uts_free_sample") or 0,
			)
		]


class CosmeticFirmHandler(AbstractMovementHandler):
	def _handle(self, ctx):
		if ctx.profile != PartyProfile.COSMETIC:
			return None
		return [
			self.plan(
				ctx,
				MovementType.KOZMETIK_FIRMAYA_VERME,
				institution_no=ctx.party_institution_no,
				document_no=ctx.adapter.document_no(),
				free_sample=ctx.doc.get("uts_free_sample") or 0,
			)
		]


class RegisteredDeliveryHandler(AbstractMovementHandler):
	def _handle(self, ctx):
		if ctx.profile != PartyProfile.REGISTERED:
			return None
		return [
			self.plan(
				ctx,
				MovementType.VERME,
				institution_no=ctx.party_institution_no,
				document_no=ctx.adapter.document_no(),
				free_sample=ctx.doc.get("uts_free_sample") or 0,
			)
		]


class UnregisteredPlaceDeliveryHandler(AbstractMovementHandler):
	def _handle(self, ctx):
		return [
			self.plan(
				ctx,
				MovementType.TANIMSIZ_YERE_VERME,
				tax_id=ctx.party.get("tax_id"),
				document_no=ctx.adapter.document_no(),
				free_sample=ctx.doc.get("uts_free_sample") or 0,
			)
		]
