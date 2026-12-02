from abc import ABC, abstractmethod

from trsbuts.constants import PartyProfile

TURKIYE_NAMES = ("Türkiye", "Turkey")


class AbstractPartyProfileHandler(ABC):
	_successor: "AbstractPartyProfileHandler | None" = None

	def set_next(self, handler: "AbstractPartyProfileHandler") -> "AbstractPartyProfileHandler":
		self._successor = handler
		return handler

	def handle(self, party_type: str, party: dict, country: str | None) -> str:
		profile = self._resolve(party_type, party, country)
		if profile:
			return profile
		if self._successor:
			return self._successor.handle(party_type, party, country)
		return PartyProfile.UNREGISTERED

	@abstractmethod
	def _resolve(self, party_type: str, party: dict, country: str | None) -> str | None: ...


class ExplicitProfileHandler(AbstractPartyProfileHandler):
	"""A profile chosen on the party always wins."""

	def _resolve(self, party_type, party, country):
		return party.get("uts_party_profile") or None


class RegisteredInstitutionHandler(AbstractPartyProfileHandler):
	def _resolve(self, party_type, party, country):
		return PartyProfile.REGISTERED if party.get("uts_institution_no") else None


class ForeignPartyHandler(AbstractPartyProfileHandler):
	def _resolve(self, party_type, party, country):
		return PartyProfile.FOREIGN if country and country not in TURKIYE_NAMES else None


class ConsumerHandler(AbstractPartyProfileHandler):
	def _resolve(self, party_type, party, country):
		return (
			PartyProfile.CONSUMER
			if party_type == "Customer" and party.get("customer_type") == "Individual"
			else None
		)


class UnregisteredPlaceHandler(AbstractPartyProfileHandler):
	def _resolve(self, party_type, party, country):
		return PartyProfile.UNREGISTERED


def party_profile_chain() -> AbstractPartyProfileHandler:
	head = ExplicitProfileHandler()
	head.set_next(RegisteredInstitutionHandler()).set_next(ForeignPartyHandler()).set_next(
		ConsumerHandler()
	).set_next(UnregisteredPlaceHandler())
	return head


def resolve_party_profile(party_type: str, party: dict, country: str | None) -> str:
	return party_profile_chain().handle(party_type, party, country)
