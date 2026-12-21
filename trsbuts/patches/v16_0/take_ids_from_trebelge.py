"""trebelge had ÜTS fields of its own (Item and Sales Invoice Item gib_tracking_kind, Sales Invoice Item
gib_tracking_ids). They are trsbuts's now: the typed medical device IDs move to the row's ÜTS Kimlikleri.

An Item marked as a medical device there but not tracked here is only listed: "ÜTS'de Takip Edilir" also starts
the ÜTS notifications of its stock documents, so the user ticks it. trebelge's columns stay in the database when
its fields are deleted, so the order of the two apps' updates does not matter."""

import frappe
from frappe.custom.doctype.custom_field.custom_field import create_custom_fields
from frappe.query_builder.functions import Coalesce

from trsbuts.custom_fields import CUSTOM_FIELDS

KIND, IDS, DEVICE = "gib_tracking_kind", "gib_tracking_ids", "TIBBICIHAZ"


def execute() -> None:
	if frappe.db.has_column("Sales Invoice Item", IDS) and frappe.db.has_column("Sales Invoice Item", KIND):
		create_custom_fields(
			{"Sales Invoice Item": CUSTOM_FIELDS["Sales Invoice Item"]}, ignore_validate=True, update=True
		)
		move_typed_ids()
	if frappe.db.has_column("Item", KIND) and frappe.db.has_column("Item", "uts_tracked"):
		report_untracked_devices()


def move_typed_ids() -> None:
	row = frappe.qb.DocType("Sales Invoice Item")
	(
		frappe.qb.update(row)
		.set(row.uts_ids, row[IDS])
		.where(row[KIND] == DEVICE)
		.where(Coalesce(row[IDS], "") != "")
		.where(Coalesce(row.uts_ids, "") == "")
	).run()


def report_untracked_devices() -> None:
	item = frappe.qb.DocType("Item")
	names = (
		frappe.qb.from_(item)
		.select(item.name)
		.where(item[KIND] == DEVICE)
		.where(Coalesce(item.uts_tracked, 0) == 0)
	).run(pluck=True)
	if names:
		frappe.log_error(
			title="ÜTS: trebelge'de tıbbi cihaz seçili, ÜTS'de Takip Edilir işaretli değil",
			message="\n".join(names),
		)
