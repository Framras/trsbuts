import time

import requests

from trsbuts.UTSTransport.AbstractTransport import TransportDecorator


class RetryTransport(TransportDecorator):
	"""Retries when the connection fails before ÜTS answers.

	An answer from ÜTS (even 5xx) is never retried for notifications: the notification may already be
	recorded. Queries are safe to repeat, so `retry_server_errors` is enabled for them.
	"""

	def __init__(self, wrapped, attempts: int = 3, backoff: float = 2.0, retry_server_errors: bool = False):
		super().__init__(wrapped)
		self._attempts = max(1, attempts)
		self._backoff = backoff
		self._retry_server_errors = retry_server_errors

	def post(self, url: str, headers: dict, payload: dict) -> tuple[int, str]:
		last_error = None
		for attempt in range(self._attempts):
			try:
				status, text = self._wrapped.post(url, headers, payload)
			except (requests.ConnectionError, requests.Timeout) as e:
				last_error = e
			else:
				if not (self._retry_server_errors and status >= 500) or attempt == self._attempts - 1:
					return status, text
			if attempt < self._attempts - 1:
				time.sleep(self._backoff * (attempt + 1))
		raise last_error
