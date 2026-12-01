import json

import requests

from trsbuts.UTSTransport.AbstractTransport import AbstractTransport


class HttpTransport(AbstractTransport):
	"""Concrete component: every ÜTS web service is called with HTTP POST and a JSON body."""

	def __init__(self, timeout: int = 60):
		self._timeout = timeout
		self._session = requests.Session()

	def post(self, url: str, headers: dict, payload: dict) -> tuple[int, str]:
		response = self._session.post(
			url,
			data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
			headers=headers,
			timeout=self._timeout,
		)
		return response.status_code, response.text
