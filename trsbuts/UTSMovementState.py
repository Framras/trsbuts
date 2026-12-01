"""State pattern for a TR UTS Movement Item row.

Bekliyor ──send ok──▶ Gönderildi ──cancel ok──▶ İptal Edildi
   │                     ▲
   └──send fail──▶ Hata ─┘ (retry)
"""

from trsbuts.constants import RowStatus


class RowState:
	status: str = ""
	can_send: bool = False
	can_cancel: bool = False

	def sent(self, row, notification_id: str, message: str = "") -> None:
		raise ValueError(f"'{self.status}' durumundaki satır gönderilemez.")

	def failed(self, row, message: str) -> None:
		row.status = RowStatus.FAILED
		row.message = message

	def cancelled(self, row, message: str = "") -> None:
		raise ValueError(f"'{self.status}' durumundaki satır iptal edilemez.")


class PendingState(RowState):
	status = RowStatus.PENDING
	can_send = True

	def sent(self, row, notification_id: str, message: str = "") -> None:
		row.status = RowStatus.SENT
		row.uts_bid = notification_id
		row.message = message


class FailedState(PendingState):
	status = RowStatus.FAILED


class SentState(RowState):
	status = RowStatus.SENT
	can_cancel = True

	def failed(self, row, message: str) -> None:
		# A failed cancel leaves the notification valid in ÜTS: keep it "sent", only record why.
		row.message = message

	def cancelled(self, row, message: str = "") -> None:
		row.status = RowStatus.CANCELLED
		row.message = message


class CancelledState(RowState):
	status = RowStatus.CANCELLED

	def failed(self, row, message: str) -> None:
		row.message = message


_STATES = {s.status: s() for s in (PendingState, FailedState, SentState, CancelledState)}


def state_of(row) -> RowState:
	return _STATES.get(getattr(row, "status", None) or RowStatus.PENDING, _STATES[RowStatus.PENDING])
