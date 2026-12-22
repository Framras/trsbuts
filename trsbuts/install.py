"""after_install / after_migrate: custom fields, reference data and default settings."""

import json
import os

import frappe
from frappe.custom.doctype.custom_field.custom_field import create_custom_fields

from trsbuts.constants import (
	CHECKED_UTS_VERSION,
	CONTENT_TYPE,
	COUNTRY_DOCTYPE,
	PRODUCTION_SERVER,
	SETTINGS_DOCTYPE,
	SPEC_REVISION,
	TEST_SERVER,
)
from trsbuts.custom_fields import CUSTOM_FIELDS, OBSOLETE_CUSTOM_FIELDS
from trsbuts.layout import keep_uts_fields_in_tab

DATA_DIR = os.path.join(os.path.dirname(__file__), "data")


def after_install():
	after_migrate()
	enable_serial_and_batch_numbers()


def enable_serial_and_batch_numbers():
	"""ÜTS tracks units by lot or serial number; ERPNext v16 hides both until this switch is on.
	Done once at install, so a later deliberate change by the user is not overridden on migrate."""
	if not frappe.db.get_single_value("Stock Settings", "enable_serial_and_batch_no_for_item"):
		frappe.db.set_single_value("Stock Settings", "enable_serial_and_batch_no_for_item", 1)


def after_migrate():
	create_custom_fields(CUSTOM_FIELDS, ignore_validate=True, update=True)
	remove_obsolete_custom_fields()
	keep_uts_fields_in_tab()
	load_countries()
	load_code_lists()
	set_default_settings()


def _load(name: str):
	with open(os.path.join(DATA_DIR, name), encoding="utf-8") as fh:
		return json.load(fh)


def remove_obsolete_custom_fields():
	for name in OBSOLETE_CUSTOM_FIELDS:
		if frappe.db.exists("Custom Field", name):
			frappe.delete_doc("Custom Field", name, ignore_permissions=True, force=True)


def load_countries():
	"""ÜTS country list (UTS-UlkeKodlari.xlsx, 242 rows) and the link from ERPNext Country."""
	for row in _load("tr_uts_country.json"):
		if frappe.db.exists(COUNTRY_DOCTYPE, row["code"]):
			frappe.db.set_value(
				COUNTRY_DOCTYPE, row["code"], "country_name", row["country_name"], update_modified=False
			)
		else:
			doc = frappe.get_doc(
				{"doctype": COUNTRY_DOCTYPE, "code": row["code"], "country_name": row["country_name"]}
			)
			if row["country"] and frappe.db.exists("Country", row["country"]):
				doc.country = row["country"]
			doc.insert(ignore_permissions=True)
		if row["country"] and frappe.db.exists("Country", row["country"]):
			if not frappe.db.get_value("Country", row["country"], "uts_country"):
				frappe.db.set_value(
					"Country", row["country"], "uts_country", row["code"], update_modified=False
				)
			if not frappe.db.get_value(COUNTRY_DOCTYPE, row["code"], "country"):
				frappe.db.set_value(
					COUNTRY_DOCTYPE, row["code"], "country", row["country"], update_modified=False
				)


def load_code_lists():
	for doctype, rows in _load("uts_code_lists.json").items():
		if not frappe.db.exists("DocType", doctype):
			continue
		for row in rows:
			if not frappe.db.exists(doctype, row["value"]):
				frappe.get_doc({"doctype": doctype, **row}).insert(ignore_permissions=True)


def set_default_settings():
	settings = frappe.get_single(SETTINGS_DOCTYPE)
	defaults = {
		"server": PRODUCTION_SERVER,
		"testserver": TEST_SERVER,
		"contenttype": CONTENT_TYPE,
		"timeout": 60,
		"send_mode": "Arka Planda",
		"uts_version": CHECKED_UTS_VERSION,
	}
	changed = False
	for field, value in defaults.items():
		if not settings.get(field):
			settings.set(field, value)
			changed = True
	if settings.spec_revision != SPEC_REVISION:
		settings.spec_revision = SPEC_REVISION
		changed = True
	# Old installs pointed at the pre-2016 host names; the document now names utsuygulama / utstest.
	if settings.server and "utsuygulama" not in settings.server and "uts.saglik.gov.tr" in settings.server:
		settings.server = PRODUCTION_SERVER
		changed = True
	if changed:
		settings.flags.ignore_permissions = True
		settings.save()
