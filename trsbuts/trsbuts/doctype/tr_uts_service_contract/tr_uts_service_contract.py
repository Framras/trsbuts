# Copyright (c) 2026, Framras AS-Izmir and contributors
# For license information, please see license.txt

"""Hizmet sunum sözleşmesi (EK-3). The contract itself is created and approved in the ÜTS interface (no web
service exists for it); here we keep its number to send Hizmet Sunum and Tüketim notifications."""

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import getdate, today

from trsbuts.constants import MOVEMENT_DOCTYPE, MovementType, RowStatus
from trsbuts.UTSRepository import UTSRepository


class TRUTSServiceContract(Document):
	def validate(self):
		if getdate(self.end_date) < getdate(self.start_date):
			frappe.throw(_("Bitiş tarihi başlangıçtan önce olamaz."))
		if not str(self.contract_no or "").isdigit():
			frappe.throw(_("ÜTS sözleşme numarası sayı olmalıdır."))
		repo = UTSRepository()
		for row in self.equipment:
			info = repo.item_info(row.item_code)
			if not info.tracked:
				frappe.throw(
					_("Satır {0}: {1} ÜTS'de takip edilen bir ürün değil.").format(row.idx, row.item_code)
				)
			row.uno = row.uno or info.product_number
		if self.status == "Aktif" and getdate(self.end_date) < getdate(today()):
			self.status = "Sona Erdi"

	def is_active(self) -> bool:
		return self.status == "Aktif" and getdate(self.start_date) <= getdate(today()) <= getdate(
			self.end_date
		)


@frappe.whitelist(methods=["POST"])
def notify_service_provision(name: str):
	"""Hizmet Sunum bildirimi for every device of the contract that is not yet in service."""
	contract = frappe.get_doc("TR UTS Service Contract", name)
	contract.check_permission("write")
	if not contract.is_active():
		frappe.throw(_("Sözleşme aktif değil."))
	rows = [r for r in contract.equipment if r.status == "Bildirilmedi"]
	if not rows:
		frappe.throw(_("Bildirilecek cihaz yok."))
	repo = UTSRepository()
	movement = frappe.new_doc(MOVEMENT_DOCTYPE)
	movement.update(
		{
			"movement_type": MovementType.HIZMET_SUNUM,
			"company": contract.company,
			"posting_date": today(),
			"reference_doctype": contract.doctype,
			"reference_name": contract.name,
			"party_type": "Customer",
			"party": contract.customer,
			"institution_no": contract.hospital_institution_no,
			"document_no": contract.contract_no,
			"service_contract": contract.name,
		}
	)
	for r in rows:
		batch_no = repo.serial_batch(r.serial_no)
		movement.append(
			"items",
			{
				"item_code": r.item_code,
				"uno": r.uno,
				"sno": r.serial_no,
				"serial_no": r.serial_no,
				"batch_no": batch_no,
				"lno": repo.lot_number(batch_no) if batch_no else None,
				"reference_row": r.name,
			},
		)
	movement.insert()
	movement.submit()
	for r in rows:
		r.db_set({"status": "Hizmette", "provision_movement": movement.name})
	return movement.name


@frappe.whitelist(methods=["POST"])
def end_service_provision(name: str, row_name: str):
	"""Hizmet Sunum Sonlandırma (3.1.26) for one device: device leaves the hospital."""
	contract = frappe.get_doc("TR UTS Service Contract", name)
	contract.check_permission("write")
	row = next((r for r in contract.equipment if r.name == row_name), None)
	if not row or not row.provision_movement:
		frappe.throw(_("Bu cihaz için hizmet sunum bildirimi yok."))
	from trsbuts.ActionNotificationService import ActionNotificationService

	movement = frappe.get_doc(MOVEMENT_DOCTYPE, row.provision_movement)
	item = next(
		(i for i in movement.items if i.reference_row == row.name and i.status == RowStatus.SENT), None
	)
	if not item:
		frappe.throw(_("Gönderilmiş hizmet sunum satırı bulunamadı."))
	# Only this device: run the cancel command on a movement view that contains just this row.
	movement.items = [item]
	invoker = ActionNotificationService().cancel(movement)
	if invoker.failed:
		frappe.throw(invoker.failed[0].message)
	item.db_set({"status": item.status, "message": item.message})
	row.db_set("status", "Sonlandırıldı")
	return item.uts_bid


def expire_contracts():
	"""Daily: mark contracts past their end date (ÜTS ends their service notifications automatically)."""
	for name in frappe.get_all(
		"TR UTS Service Contract", filters={"status": "Aktif", "end_date": ("<", today())}, pluck="name"
	):
		frappe.db.set_value("TR UTS Service Contract", name, "status", "Sona Erdi")
