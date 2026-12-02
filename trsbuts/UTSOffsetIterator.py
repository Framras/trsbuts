"""Iterator pattern over ÜTS 'Kayıt Sayısı Parametresi ile' (offset) queries.

Request:  {..., "ADT": <page size, max 500>, "OFF": <offset from previous page>}
Response: {"SNC": {"LST": [...], "OFF": "<next offset>"}}
The iterator follows OFF until ÜTS returns an empty page or no further offset.
"""

from collections.abc import Iterator

MAX_PAGE_SIZE = 500


class UTSOffsetIterator:
	def __init__(
		self,
		connection,
		path: str,
		criteria: dict | None = None,
		page_size: int = MAX_PAGE_SIZE,
		max_pages: int = 1000,
	):
		self._connection = connection
		self._path = path
		self._criteria = {k: v for k, v in (criteria or {}).items() if v not in (None, "")}
		self._page_size = min(max(1, page_size), MAX_PAGE_SIZE)
		self._max_pages = max_pages

	def __iter__(self) -> Iterator[dict]:
		offset = None
		seen_offsets = set()
		for _page in range(self._max_pages):
			payload = dict(self._criteria, ADT=self._page_size)
			if offset:
				payload["OFF"] = offset
			result = self._connection.query(self._path, payload).result
			items, offset = self.split(result)
			yield from items
			if not items or not offset or offset in seen_offsets or len(items) < self._page_size:
				return
			seen_offsets.add(offset)

	@staticmethod
	def split(result) -> tuple[list, str | None]:
		if isinstance(result, dict):
			return list(result.get("LST") or []), result.get("OFF")
		if isinstance(result, list):
			return result, None
		return [], None
