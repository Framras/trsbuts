from trsbuts.UTSCommand.AbstractUTSCommand import AbstractUTSCommand, CommandResult


class UTSCommandInvoker:
	"""Runs commands in order. With stop_on_error the first failure stops the queue (used for cancels,
	so ERPNext is not left with half of a document cancelled in ÜTS without the user knowing)."""

	def __init__(self, stop_on_error: bool = False):
		self._queue: list[AbstractUTSCommand] = []
		self._stop_on_error = stop_on_error
		self.results: list[CommandResult] = []

	def add(self, command: AbstractUTSCommand) -> "UTSCommandInvoker":
		if command.can_execute():
			self._queue.append(command)
		return self

	def run(self) -> list[CommandResult]:
		for command in self._queue:
			result = command.execute()
			self.results.append(result)
			if not result.ok and self._stop_on_error:
				break
		self._queue = []
		return self.results

	@property
	def failed(self) -> list[CommandResult]:
		return [r for r in self.results if not r.ok]

	@property
	def succeeded(self) -> list[CommandResult]:
		return [r for r in self.results if r.ok]
