from trsbuts.UTSCommand.AbstractUTSCommand import AbstractUTSCommand, CommandResult
from trsbuts.UTSMovementState import state_of
from trsbuts.UTSNotificationStrategy.AbstractNotification import UTSPayloadError
from trsbuts.UTSResponse import UTSError


class SendNotificationCommand(AbstractUTSCommand):
	def can_execute(self) -> bool:
		return state_of(self.row).can_send

	def execute(self) -> CommandResult:
		state = state_of(self.row)
		try:
			path, payload = self.strategy.build(self.movement, self.row)
			response = self.connection.notify(path, payload)
		except (UTSPayloadError, UTSError) as e:
			state.failed(self.row, str(e))
			return CommandResult(self.row.idx, False, str(e))
		notification_id = response.notification_id
		if not notification_id:
			message = "ÜTS bildirim numarası (SNC) dönmedi."
			state.failed(self.row, message)
			return CommandResult(self.row.idx, False, message)
		warnings = "; ".join(str(m) for m in response.warnings)
		state.sent(self.row, notification_id, warnings)
		return CommandResult(self.row.idx, True, warnings, notification_id)
