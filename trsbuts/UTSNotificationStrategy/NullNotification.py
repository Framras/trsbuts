from trsbuts.UTSNotificationStrategy.AbstractNotification import AbstractNotification, UTSPayloadError


class NullNotification(AbstractNotification):
	"""Null Object: returned by the factory for an unknown or empty movement type."""

	movement_type = ""
	cancellable = False

	def build(self, movement, row):
		raise UTSPayloadError("Bilinmeyen ÜTS hareket türü.")
