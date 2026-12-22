"""Custom fields on ERPNext doctypes, created/updated on install and migrate."""

from trsbuts.constants import (
	COUNTRY_DOCTYPE,
	DESTRUCTION_REASONS,
	HEK_TYPES,
	REMOVAL_REASONS,
	SERVICE_CONTRACT_DOCTYPE,
	STOCK_ENTRY_MOVEMENT_TYPES,
	PartyProfile,
)


def _tab(insert_after: str) -> dict:
	"""The ÜTS tab, right after the tab of `insert_after`; every trsbuts field of a form hangs under it.

	Not a section: Frappe moves a new section down to the next section break, past the end of the tab, into
	whichever tab follows (meta.sort_fields). On Item that was Sales, hidden while Allow Sales is off.
	`insert_after` is a field of ERPNext itself: a tab after another app's field would cut its tab in two."""
	return {"fieldname": "uts_tab", "fieldtype": "Tab Break", "label": "ÜTS", "insert_after": insert_after}


def _skip(insert_after: str) -> dict:
	return {
		"fieldname": "uts_skip",
		"fieldtype": "Check",
		"label": "ÜTS bildirimi yapma",
		"insert_after": insert_after,
		"no_copy": 1,
		"allow_on_submit": 0,
	}


def _party_fields(insert_after: str) -> list[dict]:
	return [
		_tab(insert_after),
		{
			"fieldname": "uts_institution_no",
			"fieldtype": "Data",
			"label": "ÜTS Kurum No",
			"insert_after": "uts_tab",
			"length": 20,
			"description": "ÜTS firma/kurum numarası (KRN).",
		},
		{
			"fieldname": "uts_party_profile",
			"fieldtype": "Select",
			"label": "ÜTS Profili",
			"insert_after": "uts_institution_no",
			"options": "\n" + "\n".join(PartyProfile.all()),
			"description": "Boş bırakılırsa kurum numarası, müşteri türü ve adres ülkesine göre belirlenir.",
		},
		{
			"fieldname": "uts_lookup",
			"fieldtype": "Button",
			"label": "Vergi No ile ÜTS'de Ara",
			"insert_after": "uts_party_profile",
		},
	]


def _outgoing_fields(insert_after: str) -> list[dict]:
	return [
		_tab(insert_after),
		{
			"fieldname": "uts_document_no",
			"fieldtype": "Data",
			"label": "ÜTS Belge No (BNO)",
			"insert_after": "uts_tab",
			"no_copy": 1,
			"description": "Boşsa belge numarası gönderilir (fatura / irsaliye no da yazılabilir).",
		},
		{
			"fieldname": "uts_free_sample",
			"fieldtype": "Check",
			"label": "Bedelsiz Numune",
			"insert_after": "uts_document_no",
		},
		{
			"fieldname": "uts_recall",
			"fieldtype": "Check",
			"label": "Geri Çekme Kapsamında (Geri Çekme Verme)",
			"insert_after": "uts_free_sample",
		},
		{"fieldname": "uts_column_break", "fieldtype": "Column Break", "insert_after": "uts_recall"},
		{
			"fieldname": "uts_customs_declaration_no",
			"fieldtype": "Data",
			"label": "Gümrük Beyanname No (GBN)",
			"length": 16,
			"insert_after": "uts_column_break",
			"no_copy": 1,
		},
		_skip("uts_customs_declaration_no"),
	]


def _incoming_fields(insert_after: str) -> list[dict]:
	return [
		_tab(insert_after),
		{
			"fieldname": "uts_document_no",
			"fieldtype": "Data",
			"label": "ÜTS Belge No",
			"insert_after": "uts_tab",
			"no_copy": 1,
		},
		{
			"fieldname": "uts_import_country",
			"fieldtype": "Link",
			"label": "İthal Edildiği Ülke (IEU)",
			"options": COUNTRY_DOCTYPE,
			"insert_after": "uts_document_no",
			"description": "Boşsa tedarikçi adresinin ülkesi kullanılır.",
		},
		{
			"fieldname": "uts_customs_declaration_no",
			"fieldtype": "Data",
			"label": "Gümrük Beyanname No (GBN)",
			"length": 16,
			"insert_after": "uts_import_country",
			"no_copy": 1,
		},
		{
			"fieldname": "uts_column_break",
			"fieldtype": "Column Break",
			"insert_after": "uts_customs_declaration_no",
		},
		{
			"fieldname": "uts_authorized_importer_no",
			"fieldtype": "Int",
			"label": "Yetki Veren İthalatçı Kurum No (UIK)",
			"insert_after": "uts_column_break",
			"description": "Yetkili bayi olarak ithalat bildirimi yapılacaksa.",
		},
		_skip("uts_authorized_importer_no"),
	]


CUSTOM_FIELDS = {
	"Item": [
		_tab("customs_tariff_number"),
		{
			"fieldname": "uts_tracked",
			"fieldtype": "Check",
			"label": "ÜTS'de Takip Edilir",
			"insert_after": "uts_tab",
		},
		{
			"fieldname": "uts_product_number",
			"fieldtype": "Data",
			"label": "ÜTS Ürün Numarası (UNO)",
			"length": 100,
			"insert_after": "uts_tracked",
			"depends_on": "uts_tracked",
			"description": "Boşsa GTIN/EAN barkodu kullanılır.",
		},
		{
			"fieldname": "uts_system_pack",
			"fieldtype": "Check",
			"label": "Sistem / İşlem Paketi (SİP)",
			"insert_after": "uts_product_number",
			"depends_on": "uts_tracked",
		},
		{"fieldname": "uts_column_break", "fieldtype": "Column Break", "insert_after": "uts_system_pack"},
		{
			"fieldname": "uts_manufacturer_no",
			"fieldtype": "Int",
			"label": "Üretici/İthalatçı ÜTS Kurum No",
			"insert_after": "uts_column_break",
			"depends_on": "uts_tracked",
		},
		{
			"fieldname": "uts_fetch_product",
			"fieldtype": "Button",
			"label": "ÜTS'den Ürün Bilgisi Getir",
			"insert_after": "uts_manufacturer_no",
			"depends_on": "uts_tracked",
		},
	],
	"Batch": [
		_tab("batch_id"),
		{
			"fieldname": "vendor_batch",
			"fieldtype": "Data",
			"label": "Üretici Lot No (ÜTS LNO)",
			"insert_after": "uts_tab",
			"in_list_view": 1,
			"in_standard_filter": 1,
			"description": "ÜTS'ye bu lot numarası bildirilir; boşsa Batch ID kullanılır.",
		},
		{
			"fieldname": "check_uts_by_vendor_batch",
			"fieldtype": "Button",
			"label": "ÜTS'den Sorgula",
			"insert_after": "vendor_batch",
		},
		{
			"fieldname": "individual_product",
			"fieldtype": "Table",
			"label": "Tekil Ürün",
			"options": "TR UTS Individual Product",
			"insert_after": "check_uts_by_vendor_batch",
			"read_only": 1,
		},
		{
			"fieldname": "notification",
			"fieldtype": "Table",
			"label": "Bildirimler",
			"options": "TR UTS Notification",
			"insert_after": "individual_product",
			"read_only": 1,
		},
		{
			"fieldname": "pending_individual_product",
			"fieldtype": "Table",
			"label": "Askıdaki Tekil Ürünler",
			"options": "TR UTS Pending Individual Product",
			"insert_after": "notification",
			"read_only": 1,
		},
		{
			"fieldname": "individual_product_out_of_the_system",
			"fieldtype": "Table",
			"label": "Sistem Dışına Çıkan Tekil Ürünler",
			"options": "TR UTS Individual Product Out of the System",
			"insert_after": "pending_individual_product",
			"read_only": 1,
		},
	],
	"Serial No": [
		_tab("batch_no"),
		{
			"fieldname": "uts_manufacturing_date",
			"fieldtype": "Date",
			"label": "Üretim Tarihi (ÜTS URT)",
			"insert_after": "uts_tab",
		},
		{
			"fieldname": "uts_expiry_date",
			"fieldtype": "Date",
			"label": "Son Kullanma Tarihi (ÜTS SKT)",
			"insert_after": "uts_manufacturing_date",
		},
	],
	"Customer": _party_fields("tax_id"),
	"Supplier": _party_fields("tax_id"),
	# MERSİS no, vergi no and vergi dairesi on Lead come from trtaxoffices (a required app).
	"Lead": [
		_tab("unsubscribed"),
		{
			"fieldname": "tr_uts_organization_no",
			"fieldtype": "Data",
			"label": "ÜTS Kurum No",
			"insert_after": "uts_tab",
		},
		{
			"fieldname": "check_uts_by_tax_id",
			"fieldtype": "Button",
			"label": "Vergi No ile ÜTS'de Ara",
			"insert_after": "tr_uts_organization_no",
		},
	],
	"Country": [
		_tab("code"),
		{
			"fieldname": "uts_country",
			"fieldtype": "Link",
			"label": "ÜTS Ülke Kodu",
			"options": COUNTRY_DOCTYPE,
			"insert_after": "uts_tab",
		},
	],
	"Purchase Receipt": _incoming_fields("remarks"),
	"Purchase Invoice": _incoming_fields("remarks"),
	"Delivery Note": _outgoing_fields("po_date"),
	"Sales Invoice": _outgoing_fields("po_date"),
	"Sales Invoice Item": [
		_tab("page_break"),
		{
			"fieldname": "uts_ids",
			"fieldtype": "Small Text",
			"label": "ÜTS Kimlikleri",
			"insert_after": "uts_tab",
			"print_hide": 1,
			"description": "Kutudan okunan kimlikler, her satıra bir tane: (UNO)…(LNO)…(SNO)…(URT)YYAAGG. "
			"ILAC_TIBBICIHAZ e-Faturasına olduğu gibi yazılır; boşsa ürün numarası, lot, seri ve üretim "
			"tarihinden oluşturulur.",
		},
	],
	"Stock Entry": [
		_tab("is_return"),
		{
			"fieldname": "uts_movement_type",
			"fieldtype": "Select",
			"label": "ÜTS Bildirimi",
			"options": "\n" + "\n".join(STOCK_ENTRY_MOVEMENT_TYPES),
			"insert_after": "uts_tab",
			"description": "Üretim bildirimi Manufacture amaçlı girişlerden kendiliğinden yapılır.",
		},
		{
			"fieldname": "uts_reason",
			"fieldtype": "Select",
			"label": "Gerekçe (GRK)",
			"options": "\n" + "\n".join(sorted(set(DESTRUCTION_REASONS + REMOVAL_REASONS))),
			"insert_after": "uts_movement_type",
			"depends_on": "eval:in_list(['İmha / Bertaraf','Hastanın Vücudundan Çıkarma'], doc.uts_movement_type)",
		},
		{
			"fieldname": "uts_other_reason",
			"fieldtype": "Data",
			"label": "Diğer Gerekçe (DGA)",
			"insert_after": "uts_reason",
			"depends_on": "eval:doc.uts_reason=='DIGER'",
		},
		{
			"fieldname": "uts_hek_type",
			"fieldtype": "Select",
			"label": "HEK / Zayiat Türü",
			"options": "\n" + "\n".join(HEK_TYPES),
			"insert_after": "uts_other_reason",
			"depends_on": "eval:doc.uts_movement_type=='HEK / Zayiat'",
		},
		{
			"fieldname": "uts_other_description",
			"fieldtype": "Data",
			"label": "Diğer Tür Açıklaması (DTA)",
			"insert_after": "uts_hek_type",
			"depends_on": "eval:doc.uts_hek_type=='DIGER'",
		},
		{
			"fieldname": "uts_column_break",
			"fieldtype": "Column Break",
			"insert_after": "uts_other_description",
		},
		{
			"fieldname": "uts_document_no",
			"fieldtype": "Data",
			"label": "Belge No (BNO)",
			"insert_after": "uts_column_break",
			"description": "İmha/bertaraf belge numarası; geri çekme vermede irsaliye no.",
		},
		{
			"fieldname": "uts_institution_no",
			"fieldtype": "Int",
			"label": "Kurum No (KUN)",
			"insert_after": "uts_document_no",
			"depends_on": "eval:in_list(['Geri Çekme Verme','Islah / Düzeltici Faaliyet'], doc.uts_movement_type)",
		},
		{
			"fieldname": "uts_service_contract",
			"fieldtype": "Link",
			"label": "Hizmet Sözleşmesi",
			"options": SERVICE_CONTRACT_DOCTYPE,
			"insert_after": "uts_institution_no",
			"depends_on": "eval:doc.uts_movement_type=='Tüketim'",
		},
		_skip("uts_service_contract"),
	],
	"Asset": [
		_tab("amended_from"),
		{
			"fieldname": "uts_serial_no",
			"fieldtype": "Link",
			"label": "Seri No (ÜTS Envanter)",
			"options": "Serial No",
			"insert_after": "uts_tab",
		},
		{
			"fieldname": "uts_last_calibration_date",
			"fieldtype": "Date",
			"label": "Son Kalibrasyon Tarihi",
			"insert_after": "uts_serial_no",
		},
		{
			"fieldname": "uts_last_maintenance_date",
			"fieldtype": "Date",
			"label": "Son Bakım Tarihi",
			"insert_after": "uts_last_calibration_date",
		},
		_skip("uts_last_maintenance_date"),
	],
}

# Obsolete customizations from earlier trsbuts versions.
OBSOLETE_CUSTOM_FIELDS = [
	"Lead-hub_sync_id",
	"Country-edi_xml_reference_code",
	"Batch-üts_bilgileri",
	# The ÜTS section of every form became the ÜTS tab.
	*(f"{doctype}-uts_section" for doctype in CUSTOM_FIELDS),
]
