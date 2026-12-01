from trsbuts.UTSCommand.AbstractUTSCommand import AbstractUTSCommand, CommandResult
from trsbuts.UTSMovementState import state_of
from trsbuts.UTSNotificationStrategy.AbstractNotification import UTSPayloadError
from trsbuts.UTSResponse import UTSError


class CancelNotificationCommand(AbstractUTSCommand):
	"""Sends <service>/iptal (or hizmetSunum/sonlandir) with the row's ÜTS notification id."""

	def can_execute(self) -> bool:
		return state_of(self.row).can_cancel and bool(self.row.uts_bid)

	def execute(self) -> CommandResult:
		state = state_of(self.row)
		try:
			path, payload = self.strategy.cancel(self.row.uts_bid)
			response = self.connection.notify(path, payload)
		except (UTSPayloadError, UTSError) as e:
			state.failed(self.row, str(e))
			return CommandResult(self.row.idx, False, str(e))
		state.cancelled(self.row, "; ".join(str(m) for m in response.warnings))
		return CommandResult(self.row.idx, True, notification_id=self.row.uts_bid)
