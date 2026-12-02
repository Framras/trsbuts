# Copyright (c) 2026, Framras AS-Izmir and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import cint

from trsbuts.ActionNotificationService import ActionNotificationService
from trsbuts.constants import SETTINGS_DOCTYPE, MovementStatus, RowStatus
from trsbuts.UTSNotificationFactory import UTSNotificationFactory
from trsbuts.UTSNotificationStrategy.AbstractNotification import UTSPayloadError


class TRUTSMovement(Document):
	def validate(self):
		self.status = self.status if self.docstatus else MovementStatus.DRAFT
		strategy = UTSNotificationFactory.create(self.movement_type)
		if not strategy.movement_type:
			frappe.throw(_("Geçersiz ÜTS bildirim türü: {0}").format(self.movement_type))
		for row in self.items:
			row.status = row.status or RowStatus.PENDING

	def before_submit(self):
		"""Build every payload once so a missing field stops the submit, before anything is sent."""
		strategy = UTSNotificationFactory.create(self.movement_type)
		problems = []
		for row in self.items:
			try:
				strategy.build(self, row)
			except UTSPayloadError as e:
				problems.append(_("Satır {0}: {1}").format(row.idx, e))
		if problems:
			frappe.throw("<br>".join(problems), title=_("ÜTS {0} bildirimi eksik").format(self.movement_type))

	def on_submit(self):
		settings = frappe.get_cached_doc(SETTINGS_DOCTYPE)
		if settings.send_mode == "Anında":
			self.send(raise_on_error=bool(cint(settings.stop_on_error)))
		else:
			self.db_set("status", MovementStatus.QUEUED)
			frappe.enqueue(
				"trsbuts.trsbuts.doctype.tr_uts_movement.tr_uts_movement.send_movement",
				name=self.name,
				queue="short",
				enqueue_after_commit=True,
			)

	def before_cancel(self):
		strategy = UTSNotificationFactory.create(self.movement_type)
		sent = [r for r in self.items if r.status == RowStatus.SENT]
		if sent and not strategy.cancellable:
			frappe.throw(
				_(
					"{0} bildiriminin ÜTS'de iptali yoktur. Geri almak için karşı tarafa yeniden verme bildirimi yapılmalıdır."
				).format(self.movement_type)
			)
		invoker = ActionNotificationService().cancel(self)
		self._save_rows()
		if invoker.failed:
			done = [r.uts_bid for r in self.items if r.status == RowStatus.CANCELLED]
			# The rows cancelled in ÜTS must stay cancelled even though this transaction rolls back.
			frappe.db.after_rollback.add(lambda: _persist_cancelled_rows(self.name, done))
			frappe.throw(
				_("ÜTS iptal edilemedi: {0}").format("; ".join(r.message for r in invoker.failed)),
				title=_("ÜTS"),
			)
		self.status = MovementStatus.CANCELLED

	def on_cancel(self):
		self.db_set("status", MovementStatus.CANCELLED)

	# -- sending ------------------------------------------------------------------------------------
	def send(self, raise_on_error: bool = False):
		service = ActionNotificationService()
		invoker = service.send(self)
		if invoker.failed and raise_on_error:
			# The whole ERPNext transaction is going to roll back: withdraw what ÜTS already accepted.
			compensation = service.cancel(self) if invoker.succeeded else None
			if compensation and compensation.failed:
				frappe.log_error(
					title=_("ÜTS geri alma başarısız"),
					message="\n".join(f"{r.notification_id}: {r.message}" for r in compensation.failed),
				)
			frappe.throw(
				"<br>".join(_("Satır {0}: {1}").format(r.row_idx, r.message) for r in invoker.failed),
				title=_("ÜTS bildirimi yapılamadı"),
			)
		self._save_rows()
		self.db_set("status", self._overall_status(), notify=True)
		return invoker

	def _save_rows(self):
		for row in self.items:
			if row.name and not row.is_new():
				row.db_set(
					{"status": row.status, "uts_bid": row.uts_bid, "message": row.message},
					update_modified=False,
				)

	def _overall_status(self) -> str:
		statuses = {r.status for r in self.items}
		if statuses == {RowStatus.SENT}:
			return MovementStatus.SENT
		if RowStatus.SENT in statuses:
			return MovementStatus.PARTIAL
		return MovementStatus.FAILED


def _persist_cancelled_rows(movement: str, notification_ids: list[str]):
	for bid in notification_ids:
		frappe.db.set_value(
			"TR UTS Movement Item",
			{"parent": movement, "uts_bid": bid},
			"status",
			RowStatus.CANCELLED,
			update_modified=False,
		)
	frappe.db.set_value("TR UTS Movement", movement, "status", MovementStatus.PARTIAL, update_modified=False)
	frappe.db.commit()  # nosemgrep: runs after rollback, outside the document transaction


def send_movement(name: str):
	"""Background job (and retry)."""
	doc = frappe.get_doc("TR UTS Movement", name)
	if doc.docstatus != 1:
		return
	doc.send()


@frappe.whitelist(methods=["POST"])
def retry(name: str):
	doc = frappe.get_doc("TR UTS Movement", name)
	doc.check_permission("submit")
	if doc.docstatus != 1:
		frappe.throw(_("Yalnız onaylanmış bildirimler yeniden gönderilebilir."))
	invoker = doc.send()
	return {"sent": len(invoker.succeeded), "failed": len(invoker.failed)}
