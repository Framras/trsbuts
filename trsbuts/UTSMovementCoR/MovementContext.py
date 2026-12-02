from dataclasses import dataclass, field

from trsbuts.UTSDocumentAdapter.AbstractDocumentAdapter import AbstractDocumentAdapter
from trsbuts.UTSRepository import CompanyProfile, UTSRepository


@dataclass
class MovementContext:
	adapter: AbstractDocumentAdapter
	company: CompanyProfile
	repo: UTSRepository
	party_type: str | None = None
	party: dict = field(default_factory=dict)
	profile: str | None = None

	@property
	def doc(self):
		return self.adapter.doc

	@property
	def party_institution_no(self) -> int | None:
		return self.party.get("uts_institution_no") or None


@dataclass
class MovementPlan:
	"""What to create: a TR UTS Movement of `movement_type` with header values and rows.
	`draft` plans are saved but not submitted (the user must complete them, e.g. patient data)."""

	movement_type: str
	header: dict
	rows: list[dict]
	draft: bool = False
	note: str = ""
