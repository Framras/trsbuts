app_name = "trsbuts"
app_title = "Trsbuts"
app_publisher = "Framras AS-Izmir"
app_description = "TR Ministry of Health ÜTS (Ürün Takip Sistemi) integration of medical devices for ERPNext"
app_email = "bilgi@framras.com.tr"
app_license = "MIT"

required_apps = ["erpnext", "trtaxoffices"]

add_to_apps_screen = [
	{
		"name": "trsbuts",
		"logo": "/assets/trsbuts/images/uts.svg",
		"title": "ÜTS",
		"route": "/desk/uts",
	}
]

after_install = "trsbuts.install.after_install"
after_migrate = "trsbuts.install.after_migrate"

doctype_js = {
	"Batch": "public/js/batch.js",
	"Customer": "public/js/party.js",
	"Supplier": "public/js/party.js",
	"Lead": "public/js/lead.js",
	"Item": "public/js/item.js",
}
doctype_list_js = {
	"TR UTS Individual Product to be Accepted": "public/js/pending_incoming_list.js",
}

_STOCK_DOCUMENT_EVENTS = {
	"validate": "trsbuts.events.validate_before_submit",
	"on_submit": "trsbuts.events.on_submit",
	"before_cancel": "trsbuts.events.before_cancel",
}

doc_events = {
	"Purchase Receipt": _STOCK_DOCUMENT_EVENTS,
	"Purchase Invoice": _STOCK_DOCUMENT_EVENTS,
	"Delivery Note": _STOCK_DOCUMENT_EVENTS,
	"Sales Invoice": _STOCK_DOCUMENT_EVENTS,
	"Stock Entry": _STOCK_DOCUMENT_EVENTS,
	"Asset": _STOCK_DOCUMENT_EVENTS,
	"Customer": {"validate": "trsbuts.events.validate_party"},
	"Supplier": {"validate": "trsbuts.events.validate_party"},
}

# e-Fatura of medical devices (ILAC_TIBBICIHAZ): trebelge asks for each row's IDs.
trebelge_medicine_line_ids = "trsbuts.efatura.line_ids"

scheduler_events = {
	"hourly": ["trsbuts.tasks.hourly"],
	"daily": ["trsbuts.tasks.daily"],
}
