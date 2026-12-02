"""Scheduled jobs."""

import frappe

from trsbuts.UTSRepository import UTSRepository


def hourly():
	repo = UTSRepository()
	if not repo.integration_enabled():
		return
	from trsbuts.api import sync_pending_incoming

	for company in repo.automated_companies():
		try:
			sync_pending_incoming(company=company)
		except Exception:
			frappe.log_error(title=f"ÜTS bekleyen alma senkronizasyonu: {company}")


def daily():
	from trsbuts.trsbuts.doctype.tr_uts_service_contract.tr_uts_service_contract import expire_contracts

	expire_contracts()
	repo = UTSRepository()
	if not repo.integration_enabled():
		return
	from trsbuts.api import sync_declined_lists

	for company in repo.automated_companies():
		try:
			sync_declined_lists(company=company)
		except Exception:
			frappe.log_error(title=f"ÜTS almak istenmeyen listeleri: {company}")
	_retry_failed_movements()


def _retry_failed_movements():
	"""Movements left 'Kuyrukta' or 'Hata' (e.g. ÜTS was down) are retried once a day."""
	from trsbuts.constants import MOVEMENT_DOCTYPE, MovementStatus

	for name in frappe.get_all(
		MOVEMENT_DOCTYPE,
		filters={
			"docstatus": 1,
			"status": ("in", [MovementStatus.QUEUED, MovementStatus.FAILED, MovementStatus.PARTIAL]),
		},
		pluck="name",
		limit=500,
	):
		frappe.enqueue(
			"trsbuts.trsbuts.doctype.tr_uts_movement.tr_uts_movement.send_movement", name=name, queue="long"
		)
