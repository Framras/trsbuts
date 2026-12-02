from abc import ABC, abstractmethod

from trsbuts.UTSMovementCoR.MovementContext import MovementContext, MovementPlan


class AbstractMovementHandler(ABC):
	_successor: "AbstractMovementHandler | None" = None

	def set_next(self, handler: "AbstractMovementHandler") -> "AbstractMovementHandler":
		self._successor = handler
		return handler

	def handle(self, ctx: MovementContext) -> list[MovementPlan]:
		plans = self._handle(ctx)
		if plans is not None:
			return plans
		return self._successor.handle(ctx) if self._successor else []

	@abstractmethod
	def _handle(self, ctx: MovementContext) -> list[MovementPlan] | None:
		"""Return plans (possibly empty) when responsible, or None to pass on."""

	# -- helpers for concrete handlers ---------------------------------------------------------------
	@staticmethod
	def plan(
		ctx: MovementContext,
		movement_type: str,
		lines=None,
		draft: bool = False,
		note: str = "",
		rows: list[dict] | None = None,
		**header,
	) -> MovementPlan:
		adapter = ctx.adapter
		base = {
			"company": adapter.company,
			"posting_date": adapter.posting_date,
			"reference_doctype": adapter.doc.doctype,
			"reference_name": adapter.doc.name,
			"party_type": ctx.party_type,
			"party": adapter.party,
		}
		base.update({k: v for k, v in header.items() if v not in (None, "")})
		if rows is None:
			rows = [line.as_movement_row() for line in (lines if lines is not None else adapter.lines())]
		return MovementPlan(movement_type, base, rows, draft, note)
