from trsbuts.UTSPayloadBuilder.UTSPayloadBuilder import UTSPayloadBuilder


class UTSPayloadDirector:
	"""Runs the builder steps a strategy declares and returns the candidate payload."""

	def __init__(self, builder: UTSPayloadBuilder | None = None):
		self._builder = builder or UTSPayloadBuilder()

	def make(self, strategy, movement, row, by_udi: bool = False) -> dict:
		b = self._builder.reset()
		b.set_product(row)
		if by_udi:
			b.set_quantity_for_udi(row)
		if strategy.sub_product_code:
			b.set_sub_products(row, strategy.sub_product_code)
		b.set_counterparty(movement, strategy.institution_code)
		b.set_document(movement)
		b.set_reference(row, strategy.reference_code)
		if strategy.uses_reason:
			b.set_reason(movement)
		if strategy.uses_hek_type:
			b.set_hek_type(movement)
		if strategy.person_name_codes:
			b.set_person(movement, strategy.person_name_codes)
		if strategy.uses_inventory:
			b.set_inventory(movement)
		b.set_idempotency_key(movement, row)
		return b.get_payload()
