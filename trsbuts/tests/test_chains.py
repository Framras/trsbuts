"""Which notification an ERPNext document produces (chains of responsibility) – with a fake repository."""

from types import SimpleNamespace as NS

from frappe.tests import UnitTestCase

from trsbuts.constants import MovementType, PartyProfile
from trsbuts.UTSDocumentAdapter.UTSLine import UTSLine
from trsbuts.UTSMovementCoR import chains
from trsbuts.UTSMovementCoR.MovementContext import MovementContext
from trsbuts.UTSPartyCoR.PartyProfileHandlers import resolve_party_profile
from trsbuts.UTSRepository import CompanyProfile


class Doc(dict):
	__getattr__ = dict.get


class FakeRepo:
	def __init__(self, original=None, pending=None):
		self._original = original or []
		self._pending = pending

	def original_rows(self, doctype, name):
		return self._original

	def movement_type(self, movement):
		return {
			"M-VERME": MovementType.VERME,
			"M-TANIMSIZ": MovementType.TANIMSIZ_YERE_VERME,
			"M-ITHALAT": MovementType.ITHALAT,
		}[movement]

	def pending_incoming_bid(self, kind, sender, uno, lno=None, sno=None):
		return self._pending

	def uts_country_code(self, country):
		return {"Germany": "004"}.get(country)

	def address_country(self, address):
		return None


class FakeAdapter:
	def __init__(self, doc, lines, direction, party="P1", party_type="Customer"):
		self.doc = doc
		self._lines = lines
		self.direction = direction
		self.party_type = party_type
		self.company = "C"
		self.posting_date = "2026-11-20"
		self.party = party

	@property
	def is_return(self):
		return bool(self.doc.get("is_return"))

	def lines(self):
		return self._lines

	def document_no(self):
		return self.doc.get("uts_document_no") or self.doc.name

	def party_address(self):
		return None


def company(**roles):
	base = dict(
		company="C",
		institution_no=99,
		use_test=False,
		automation=True,
		manufacturer=False,
		importer=False,
		distributor=True,
		service_provider=False,
		healthcare_provider=False,
		sales_point=False,
	)
	base.update(roles)
	return CompanyProfile(**base)


LINE = UTSLine(item_code="I1", uno="869", qty=3, batch_no="B1", lno="LOT1")


def run(doc, profile, direction, party=None, company_profile=None, repo=None, lines=(LINE,)):
	adapter = FakeAdapter(doc, list(lines), direction)
	ctx = MovementContext(
		adapter=adapter,
		company=company_profile or company(),
		repo=repo or FakeRepo(),
		party_type=adapter.party_type,
		party=party or {},
		profile=profile,
	)
	return chains.chain_for(adapter).handle(ctx)


class TestPartyProfile(UnitTestCase):
	def test_resolution_order(self):
		self.assertEqual(
			resolve_party_profile(
				"Customer", {"uts_party_profile": PartyProfile.COSMETIC, "uts_institution_no": "5"}, None
			),
			PartyProfile.COSMETIC,
		)
		self.assertEqual(
			resolve_party_profile("Customer", {"uts_institution_no": "5"}, "Germany"), PartyProfile.REGISTERED
		)
		self.assertEqual(resolve_party_profile("Supplier", {}, "Germany"), PartyProfile.FOREIGN)
		self.assertEqual(
			resolve_party_profile("Customer", {"customer_type": "Individual"}, "Türkiye"),
			PartyProfile.CONSUMER,
		)
		self.assertEqual(
			resolve_party_profile("Customer", {"customer_type": "Company"}, "Türkiye"),
			PartyProfile.UNREGISTERED,
		)


class TestOutgoing(UnitTestCase):
	def test_registered_customer_gets_verme(self):
		[plan] = run(
			Doc(doctype="Delivery Note", name="DN-1"),
			PartyProfile.REGISTERED,
			"out",
			{"uts_institution_no": "77"},
		)
		self.assertEqual(plan.movement_type, MovementType.VERME)
		self.assertEqual(plan.header["institution_no"], "77")
		self.assertEqual(plan.header["document_no"], "DN-1")
		self.assertEqual(plan.rows[0]["adt"], 3)

	def test_recall_wins(self):
		[plan] = run(
			Doc(doctype="Delivery Note", name="DN-1", uts_recall=1),
			PartyProfile.REGISTERED,
			"out",
			{"uts_institution_no": "77"},
		)
		self.assertEqual(plan.movement_type, MovementType.GERI_CEKME_VERME)

	def test_profiles(self):
		cases = {
			PartyProfile.FOREIGN: MovementType.IHRACAT,
			PartyProfile.CONSUMER: MovementType.TUKETICIYE_VERME,
			PartyProfile.COSMETIC: MovementType.KOZMETIK_FIRMAYA_VERME,
			PartyProfile.UNREGISTERED: MovementType.TANIMSIZ_YERE_VERME,
		}
		for profile, expected in cases.items():
			[plan] = run(
				Doc(doctype="Delivery Note", name="DN-1", customer_name="Ali Veli"),
				profile,
				"out",
				{"tax_id": "123"},
			)
			self.assertEqual(plan.movement_type, expected, profile)

	def test_consumer_name_split(self):
		[plan] = run(
			Doc(doctype="Delivery Note", name="DN", customer_name="Ayşe Nur Kaya"),
			PartyProfile.CONSUMER,
			"out",
		)
		self.assertEqual((plan.header["first_name"], plan.header["last_name"]), ("Ayşe Nur", "Kaya"))
		self.assertEqual(plan.header["institution_no"], 99)  # own institution as selling point


class TestReturns(UnitTestCase):
	def test_return_of_unregistered_sale_references_original(self):
		repo = FakeRepo(
			original=[
				{
					"parent": "M-TANIMSIZ",
					"item_code": "I1",
					"batch_no": "B1",
					"serial_no": None,
					"uts_bid": "orig-1",
				}
			]
		)
		[plan] = run(
			Doc(doctype="Delivery Note", name="DN-R", is_return=1, return_against="DN-1"),
			PartyProfile.UNREGISTERED,
			"out",
			repo=repo,
		)
		self.assertEqual(plan.movement_type, MovementType.TANIMSIZ_YERDEN_IADE_ALMA)
		self.assertEqual(plan.rows[0]["ref_bid"], "orig-1")

	def test_return_of_verme_is_alma_with_pending_vbi(self):
		repo = FakeRepo(
			original=[
				{"parent": "M-VERME", "item_code": "I1", "batch_no": "B1", "serial_no": None, "uts_bid": "o"}
			],
			pending="vbi-9",
		)
		[plan] = run(
			Doc(doctype="Delivery Note", name="DN-R", is_return=1, return_against="DN-1"),
			PartyProfile.REGISTERED,
			"out",
			{"uts_institution_no": "77"},
			repo=repo,
		)
		self.assertEqual(plan.movement_type, MovementType.ALMA)
		self.assertEqual(plan.rows[0]["ref_bid"], "vbi-9")

	def test_purchase_return_of_import(self):
		repo = FakeRepo(
			original=[
				{
					"parent": "M-ITHALAT",
					"item_code": "I1",
					"batch_no": "B1",
					"serial_no": None,
					"uts_bid": "o",
				}
			]
		)
		[plan] = run(
			Doc(
				doctype="Purchase Receipt",
				name="PR-R",
				is_return=1,
				return_against="PR-1",
				uts_customs_declaration_no="G1",
			),
			PartyProfile.FOREIGN,
			"in",
			repo=repo,
		)
		self.assertEqual(plan.movement_type, MovementType.MAHRECINE_IADE_ETME)
		self.assertEqual(plan.header["customs_declaration_no"], "G1")


class TestIncoming(UnitTestCase):
	def test_registered_supplier_is_alma(self):
		[plan] = run(
			Doc(doctype="Purchase Receipt", name="PR-1"),
			PartyProfile.REGISTERED,
			"in",
			{"uts_institution_no": "55"},
			repo=FakeRepo(pending="vbi-1"),
		)
		self.assertEqual(plan.movement_type, MovementType.ALMA)
		self.assertEqual(plan.rows[0]["ref_bid"], "vbi-1")

	def test_foreign_supplier_is_import_for_importer(self):
		[plan] = run(
			Doc(doctype="Purchase Receipt", name="PR-1", uts_import_country="004"),
			PartyProfile.FOREIGN,
			"in",
			company_profile=company(importer=True),
		)
		self.assertEqual(plan.movement_type, MovementType.ITHALAT)
		self.assertEqual(plan.header["import_country"], "004")

	def test_authorized_dealer_import(self):
		[plan] = run(
			Doc(doctype="Purchase Receipt", name="PR-1", uts_authorized_importer_no=123),
			PartyProfile.FOREIGN,
			"in",
		)
		self.assertEqual(plan.movement_type, MovementType.ITHALAT_YETKILI_BAYI)
		self.assertEqual(plan.header["manufacturer_institution_no"], 123)
