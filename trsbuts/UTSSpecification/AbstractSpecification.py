from abc import ABC, abstractmethod


class AbstractSpecification(ABC):
	"""A rule over a candidate (usually a payload dict). `message` explains a failure."""

	message: str = ""

	@abstractmethod
	def is_satisfied_by(self, candidate) -> bool: ...

	def failure(self, candidate) -> str | None:
		return None if self.is_satisfied_by(candidate) else self.describe(candidate)

	def describe(self, candidate) -> str:
		return self.message

	def __and__(self, other: "AbstractSpecification") -> "AbstractSpecification":
		return AndSpecification(self, other)

	def __or__(self, other: "AbstractSpecification") -> "AbstractSpecification":
		return OrSpecification(self, other)

	def __invert__(self) -> "AbstractSpecification":
		return NotSpecification(self)


class AndSpecification(AbstractSpecification):
	def __init__(self, *specs: AbstractSpecification):
		self._specs = specs

	def is_satisfied_by(self, candidate) -> bool:
		return all(s.is_satisfied_by(candidate) for s in self._specs)

	def describe(self, candidate) -> str:
		return "; ".join(filter(None, (s.failure(candidate) for s in self._specs)))


class OrSpecification(AbstractSpecification):
	def __init__(self, *specs: AbstractSpecification):
		self._specs = specs

	def is_satisfied_by(self, candidate) -> bool:
		return any(s.is_satisfied_by(candidate) for s in self._specs)

	def describe(self, candidate) -> str:
		return " / ".join(s.describe(candidate) for s in self._specs)


class NotSpecification(AbstractSpecification):
	def __init__(self, spec: AbstractSpecification):
		self._spec = spec

	def is_satisfied_by(self, candidate) -> bool:
		return not self._spec.is_satisfied_by(candidate)

	def describe(self, candidate) -> str:
		return f"not({self._spec.describe(candidate)})"
