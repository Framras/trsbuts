from abc import ABC, abstractmethod
from dataclasses import dataclass


@dataclass
class CommandResult:
	row_idx: int
	ok: bool
	message: str = ""
	notification_id: str | None = None


class AbstractUTSCommand(ABC):
	def __init__(self, movement, row, strategy, connection):
		self.movement = movement
		self.row = row
		self.strategy = strategy
		self.connection = connection

	@abstractmethod
	def can_execute(self) -> bool: ...

	@abstractmethod
	def execute(self) -> CommandResult: ...
