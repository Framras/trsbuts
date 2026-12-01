from trsbuts.UTSDocumentAdapter.AbstractDocumentAdapter import AbstractDocumentAdapter
from trsbuts.UTSDocumentAdapter.UTSLine import UTSLine


class AssetAdapter(AbstractDocumentAdapter):
	"""A fixed asset is one serial tracked unit (Asset.uts_serial_no) – Envanter bildirimi (EK-1)."""

	def lines(self) -> list[UTSLine]:
		info = self.repo.item_info(self.doc.item_code)
		serial_no = self.doc.get("uts_serial_no")
		if not info.tracked or not serial_no:
			return []
		batch_no = self.repo.serial_batch(serial_no)
		return [
			UTSLine(
				item_code=self.doc.item_code,
				uno=info.product_number,
				qty=1,
				batch_no=batch_no,
				lno=self.repo.lot_number(batch_no) if batch_no else None,
				serial_no=serial_no,
				origin_country=info.origin_country,
			)
		]

	@property
	def posting_date(self):
		return self.doc.get("available_for_use_date") or self.doc.get("purchase_date")
