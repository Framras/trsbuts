"""Facade for hareket bildirimleri: send or cancel every row of a TR UTS Movement."""

from trsbuts.UTSCommand.CancelNotificationCommand import CancelNotificationCommand
from trsbuts.UTSCommand.SendNotificationCommand import SendNotificationCommand
from trsbuts.UTSCommand.UTSCommandInvoker import UTSCommandInvoker
from trsbuts.UTSConnection import UTSConnection
from trsbuts.UTSNotificationFactory import UTSNotificationFactory


class ActionNotificationService:
	def __init__(self, connection: UTSConnection | None = None):
		self._connection = connection

	def _connection_for(self, movement) -> UTSConnection:
		return self._connection or UTSConnection.get(movement.company)

	def send(self, movement) -> UTSCommandInvoker:
		strategy = UTSNotificationFactory.create(movement.movement_type)
		connection = self._connection_for(movement)
		invoker = UTSCommandInvoker()
		for row in movement.items:
			invoker.add(SendNotificationCommand(movement, row, strategy, connection))
		invoker.run()
		return invoker

	def cancel(self, movement) -> UTSCommandInvoker:
		strategy = UTSNotificationFactory.create(movement.movement_type)
		connection = self._connection_for(movement)
		invoker = UTSCommandInvoker(stop_on_error=True)
		for row in movement.items:
			invoker.add(CancelNotificationCommand(movement, row, strategy, connection))
		invoker.run()
		return invoker
