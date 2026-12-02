from dataclasses import dataclass


@dataclass(frozen=True)
class UTSLine:
	"""Value Object: one ÜTS tracked unit (serial) or lot (batch + quantity) on a document row."""

	item_code: str
	uno: str | None
	qty: int
	batch_no: str | None = None
	lno: str | None = None
	serial_no: str | None = None
	urt: object = None  # manufacturing date
	skt: object = None  # expiry date
	origin_country: str | None = None  # ÜTS country code
	row_name: str | None = None
	system_pack: bool = False

	@property
	def sno(self) -> str | None:
		return self.serial_no

	def as_movement_row(self) -> dict:
		return {
			"item_code": self.item_code,
			"uno": self.uno,
			"lno": self.lno,
			"sno": self.serial_no,
			"adt": None if self.serial_no else self.qty,
			"urt": self.urt,
			"skt": self.skt,
			"origin_country": self.origin_country,
			"batch_no": self.batch_no,
			"serial_no": self.serial_no,
			"reference_row": self.row_name,
		}
