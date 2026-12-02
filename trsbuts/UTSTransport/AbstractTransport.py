from abc import ABC, abstractmethod


class AbstractTransport(ABC):
	"""Component interface of the Decorator pattern."""

	@abstractmethod
	def post(self, url: str, headers: dict, payload: dict) -> tuple[int, str]:
		"""POST payload as JSON and return (http status, response text)."""


class TransportDecorator(AbstractTransport):
	"""Base decorator: forwards to the wrapped transport."""

	def __init__(self, wrapped: AbstractTransport):
		self._wrapped = wrapped

	def post(self, url: str, headers: dict, payload: dict) -> tuple[int, str]:
		return self._wrapped.post(url, headers, payload)
