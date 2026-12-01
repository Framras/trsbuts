"""Stock Entry: production (incl. system/procedure packs) and the explicitly chosen notification types."""

import json
from collections import defaultdict

import frappe
from frappe import _
from frappe.utils import flt

from trsbuts.constants import MovementType
from trsbuts.UTSMovementCoR.AbstractMovementHandler import AbstractMovementHandler
from trsbuts.UTSNotificationFactory import UTSNotificationFactory

INCOMING_TYPES = {MovementType.KULLANIMDAN_ALMA}


class ManufactureHandler(AbstractMovementHandler):
	def _handle(self, ctx):
		if ctx.adapter.purpose != "Manufacture":
			return None
		finished = ctx.adapter.finished_lines()
		if not finished:
			return []
		if not ctx.company.manufacturer:
			return []
		rows = [line.as_movement_row() for line in finished]
		consumed = ctx.adapter.consumed_lines()
		for line, row in zip(finished, rows, strict=True):
			if line.system_pack:
				row["sub_products"] = json.dumps(self._sub_products(ctx, line, consumed), ensure_ascii=False)
		return [self.plan(ctx, MovementType.URETIM, rows=rows)]

	@staticmethod
	def _sub_products(ctx, pack_line, consumed) -> list[dict]:
		"""EK-2: each listed sub-product lot is used `usage × pack count` times, so a component consumed from
		several lots cannot be expressed in one notification – the entry has to be split by lot."""
		pack_count = ctx.adapter.finished_qty(pack_line.item_code) or 1
		by_item = defaultdict(list)
		for line in consumed:
			by_item[line.item_code].append(line)
		result = []
		for item_code, lines in by_item.items():
			lots = {l.batch_no for l in lines if not l.serial_no}
			if len(lots) > 1:
				frappe.throw(
					_(
						"Sistem/işlem paketi {0}: alt ürün {1} birden fazla lottan tüketilmiş. ÜTS her lotu "
						"paket adedi kadar kullanır (EK-2); stok girişini lot bazında bölün."
					).format(pack_line.item_code, item_code)
				)
			for l in lines:
				if l.serial_no:
					result.append({"UNO": l.uno, "SNO": l.serial_no})
				else:
					usage = flt(l.qty) / pack_count
					if usage != int(usage):
						frappe.throw(
							_("Sistem/işlem paketi {0}: {1} kullanım adedi tam sayı değil ({2}).").format(
								pack_line.item_code, item_code, usage
							)
						)
					result.append({"UNO": l.uno, "LNO": l.lno, "ADT": int(usage)})
		return result


class ExplicitStockEntryTypeHandler(AbstractMovementHandler):
	"""Stock Entry.uts_movement_type chosen by the user (HEK, imha, tüketim, kullanım …)."""

	def _handle(self, ctx):
		movement_type = ctx.doc.get("uts_movement_type")
		if not movement_type:
			return None
		strategy = UTSNotificationFactory.create(movement_type)
		lines = (
			ctx.adapter.incoming_lines() if movement_type in INCOMING_TYPES else ctx.adapter.outgoing_lines()
		)
		header = {
			"document_no": ctx.doc.get("uts_document_no") or ctx.doc.name,
			"reason": ctx.doc.get("uts_reason"),
			"other_reason": ctx.doc.get("uts_other_reason"),
			"hek_type": ctx.doc.get("uts_hek_type"),
			"other_description": ctx.doc.get("uts_other_description"),
			"institution_no": ctx.doc.get("uts_institution_no"),
			"service_contract": ctx.doc.get("uts_service_contract"),
		}
		if movement_type == MovementType.TUKETIM and ctx.doc.get("uts_service_contract"):
			contract = (
				frappe.db.get_value(
					"TR UTS Service Contract",
					ctx.doc.uts_service_contract,
					["contract_no", "hospital_institution_no"],
					as_dict=True,
				)
				or {}
			)
			header["document_no"] = contract.get("contract_no")
			header["consumption_institution_no"] = contract.get("hospital_institution_no")
		return [self.plan(ctx, movement_type, lines=lines, draft=strategy.requires_manual_data, **header)]
