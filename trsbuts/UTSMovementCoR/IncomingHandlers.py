"""Purchase Receipt / Purchase Invoice (update stock) – units enter our stock."""

from frappe import _
from frappe.utils import cint

from trsbuts.constants import MovementType, PartyProfile
from trsbuts.UTSMovementCoR.AbstractMovementHandler import AbstractMovementHandler


class RegisteredSupplierReceiptHandler(AbstractMovementHandler):
	"""Supplier registered in ÜTS made a Verme to us → Alma (VBI from the pending incoming list)."""

	def _handle(self, ctx):
		if ctx.profile != PartyProfile.REGISTERED:
			return None
		rows = [l.as_movement_row() for l in ctx.adapter.lines()]
		for row in rows:
			row["ref_bid"] = ctx.repo.pending_incoming_bid(
				"Verme", ctx.party_institution_no, row.get("uno"), row.get("lno"), row.get("sno")
			)
		return [self.plan(ctx, MovementType.ALMA, rows=rows, institution_no=ctx.party_institution_no)]


class _ImportBase(AbstractMovementHandler):
	def _import_header(self, ctx) -> dict:
		import_country = ctx.doc.get("uts_import_country") or ctx.repo.uts_country_code(
			ctx.repo.address_country(ctx.adapter.party_address()) or ctx.party.get("country")
		)
		return {
			"import_country": import_country,
			"import_date": ctx.adapter.posting_date,
			"customs_declaration_no": ctx.doc.get("uts_customs_declaration_no"),
		}


class AuthorizedDealerImportHandler(_ImportBase):
	"""Yetkili bayi: we import on behalf of the importer whose ÜTS number is on the document."""

	def _handle(self, ctx):
		uik = cint(ctx.doc.get("uts_authorized_importer_no"))
		if not uik:
			return None
		return [
			self.plan(
				ctx,
				MovementType.ITHALAT_YETKILI_BAYI,
				manufacturer_institution_no=uik,
				**self._import_header(ctx),
			)
		]


class ImportHandler(_ImportBase):
	def _handle(self, ctx):
		if not ctx.company.importer:
			return None
		if ctx.profile not in (PartyProfile.FOREIGN, PartyProfile.UNREGISTERED):
			return None
		return [self.plan(ctx, MovementType.ITHALAT, **self._import_header(ctx))]


class UnresolvedIncomingHandler(AbstractMovementHandler):
	def _handle(self, ctx):
		import frappe

		frappe.throw(
			_(
				"{0} için ÜTS bildirimi belirlenemedi: tedarikçinin ÜTS kurum numarası yok ve şirket ithalatçı rolünde değil. "
				"Tedarikçiye ÜTS kurum numarasını girin, şirket ÜTS ayarlarında ithalatçı rolünü açın ya da belgede "
				"'ÜTS bildirimi yapma' seçeneğini işaretleyin."
			).format(ctx.doc.name),
			title=_("ÜTS"),
		)
