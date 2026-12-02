"""systemtoken / testsystemtoken changed from Data to Password: move plain values into __Auth."""

import frappe
from frappe.utils.password import set_encrypted_password

DOCTYPE = "TR UTS Company Settings"


def execute():
	if not frappe.db.table_exists(DOCTYPE):
		return
	columns = frappe.db.get_table_columns(DOCTYPE)
	for field in ("systemtoken", "testsystemtoken"):
		if field not in columns:
			continue
		for name, value in frappe.db.sql(f"select name, `{field}` from `tab{DOCTYPE}`"):
			if value and set(value) != {"*"}:
				set_encrypted_password(DOCTYPE, name, value, field)
				frappe.db.sql(
					f"update `tab{DOCTYPE}` set `{field}`=%s where name=%s", ("*" * len(value), name)
				)
