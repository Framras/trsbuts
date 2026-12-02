from trsbuts.constants import MovementType
from trsbuts.UTSMovementCoR.AbstractMovementHandler import AbstractMovementHandler


class InventoryHandler(AbstractMovementHandler):
	"""EK-1: healthcare providers and medical service providers report fixed-asset devices (Envanter)."""

	def _handle(self, ctx):
		if not (ctx.company.healthcare_provider or ctx.company.service_provider):
			return []
		lines = ctx.adapter.lines()
		if not lines:
			return []
		info = ctx.repo.item_info(ctx.doc.item_code)
		return [
			self.plan(
				ctx,
				MovementType.ENVANTER,
				lines=lines,
				draft=not info.manufacturer_no,
				manufacturer_institution_no=info.manufacturer_no,
				inventory_date=ctx.adapter.posting_date,
				last_calibration_date=ctx.doc.get("uts_last_calibration_date"),
				last_maintenance_date=ctx.doc.get("uts_last_maintenance_date"),
			)
		]
