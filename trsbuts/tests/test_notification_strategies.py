"""Payloads built by the notification strategies, checked against the examples of spec rev. 1.1.02."""

from types import SimpleNamespace as NS

from frappe.tests import UnitTestCase

from trsbuts.constants import NOTIFICATION_ROOT, MovementType
from trsbuts.UTSNotificationFactory import STRATEGIES, UTSNotificationFactory
from trsbuts.UTSNotificationStrategy.AbstractNotification import UTSPayloadError
from trsbuts.UTSNotificationStrategy.NullNotification import NullNotification


def movement(**kw):
	base = dict(name="UTS-2026-00001", posting_date="2026-11-20", free_sample=None, institution_no=None)
	base.update(kw)
	return NS(**base)


def row(**kw):
	base = dict(
		idx=1,
		uno=None,
		lno=None,
		sno=None,
		udi=None,
		adt=None,
		urt=None,
		skt=None,
		origin_country=None,
		ref_bid=None,
		sub_products=None,
	)
	base.update(kw)
	return NS(**base)


class TestRegistry(UnitTestCase):
	def test_every_movement_type_has_a_strategy(self):
		self.assertEqual(sorted(UTSNotificationFactory.movement_types()), sorted(MovementType.all()))
		self.assertEqual(len(STRATEGIES), len(MovementType.all()))

	def test_unknown_type_is_null_object(self):
		self.assertIsInstance(UTSNotificationFactory.create("yok"), NullNotification)
		with self.assertRaises(UTSPayloadError):
			UTSNotificationFactory.create(None).build(movement(), row())

	def test_paths_follow_the_document(self):
		for cls in STRATEGIES:
			s = cls()
			self.assertTrue(s.notify_path().startswith(NOTIFICATION_ROOT + "/"), s)
			self.assertTrue(s.notify_path().endswith("/ekle"), s)
			if s.supports_udi():
				self.assertTrue(s.notify_path(True).endswith("/ekle/essizKimlik"), s)
		self.assertEqual(
			UTSNotificationFactory.create(MovementType.VERME).notify_path(),
			"/UTS/uh/rest/bildirim/verme/ekle",
		)
		self.assertEqual(
			UTSNotificationFactory.create(MovementType.ITHALAT_YETKILI_BAYI).cancel_path(),
			"/UTS/uh/rest/bildirim/ithalat/iptal",
		)
		self.assertEqual(
			UTSNotificationFactory.create(MovementType.HIZMET_SUNUM).cancel_path(),
			"/UTS/uh/rest/bildirim/hizmetSunum/sonlandir",
		)

	def test_receipts_have_no_cancel(self):
		for t in (MovementType.ALMA, MovementType.GERI_CEKME_ALMA):
			s = UTSNotificationFactory.create(t)
			self.assertIsNone(s.cancel_path())
			with self.assertRaises(UTSPayloadError):
				s.cancel("x")

	def test_removed_fields_are_never_sent(self):
		# GTK was removed from the document; the old stock services do not exist any more.
		for cls in STRATEGIES:
			self.assertNotIn("GTK", cls.product_fields)
		self.assertNotIn("SIP", UTSNotificationFactory.create(MovementType.ITHALAT).product_fields)


class TestPayloads(UnitTestCase):
	def test_lot_production(self):
		path, payload = UTSNotificationFactory.create(MovementType.URETIM).build(
			movement(),
			row(uno="1111111110324", lno="250515186001", adt=100, urt="2016-03-02", skt="2019-03-02"),
		)
		self.assertEqual(path, "/UTS/uh/rest/bildirim/uretim/ekle")
		self.assertEqual(
			payload,
			{
				"UNO": "1111111110324",
				"LNO": "250515186001",
				"URT": "2016-03-02",
				"SKT": "2019-03-02",
				"ADT": 100,
				"BKKI": "UTS-2026-00001-1",
			},
		)

	def test_serial_unit_never_sends_quantity(self):
		_, payload = UTSNotificationFactory.create(MovementType.URETIM).build(
			movement(), row(uno="1111111110010", sno="KYY012345678999", adt=1, urt="2016-03-02")
		)
		self.assertNotIn("ADT", payload)
		self.assertEqual(payload["SNO"], "KYY012345678999")

	def test_import_country_codes_are_strings(self):
		_, payload = UTSNotificationFactory.create(MovementType.ITHALAT).build(
			movement(
				import_country="038", import_date="2026-11-01", customs_declaration_no="15343100IM003176"
			),
			row(uno="1", lno="L1", adt=5, urt="2026-01-01", origin_country="400"),
		)
		self.assertEqual(payload["IEU"], "038")
		self.assertEqual(payload["MEU"], "400")
		self.assertEqual(payload["ITT"], "2026-11-01")
		self.assertNotIn("GIT", payload)

	def test_turkish_origin_cannot_be_imported(self):
		with self.assertRaises(UTSPayloadError):
			UTSNotificationFactory.create(MovementType.ITHALAT).build(
				movement(import_country="038"),
				row(uno="1", lno="L1", adt=5, urt="2026-01-01", origin_country="052"),
			)

	def test_delivery_requires_institution_and_document(self):
		s = UTSNotificationFactory.create(MovementType.VERME)
		with self.assertRaises(UTSPayloadError) as e:
			s.build(movement(), row(uno="1", lno="L", adt=2))
		self.assertIn("KUN", str(e.exception))
		_, payload = s.build(
			movement(institution_no=7, document_no="IRS-1", free_sample=0), row(uno="1", lno="L", adt=2)
		)
		self.assertEqual(
			payload,
			{"UNO": "1", "LNO": "L", "ADT": 2, "KUN": 7, "BNO": "IRS-1", "GIT": "2026-11-20", "BEN": "HAYIR"},
		)

	def test_delivery_by_udi_uses_essiz_kimlik(self):
		path, payload = UTSNotificationFactory.create(MovementType.VERME).build(
			movement(institution_no=7, document_no="1"), row(udi="0101234")
		)
		self.assertTrue(path.endswith("/verme/ekle/essizKimlik"))
		self.assertEqual(payload["UDI"], "0101234")
		self.assertEqual(payload["ADT"], 1)
		self.assertNotIn("UNO", payload)

	def test_expired_unit_cannot_be_delivered(self):
		with self.assertRaises(UTSPayloadError):
			UTSNotificationFactory.create(MovementType.VERME).build(
				movement(institution_no=7, document_no="1", posting_date="2026-11-20"),
				row(uno="1", lno="L", adt=1, skt="2026-01-01"),
			)
		# destruction is allowed for expired units
		UTSNotificationFactory.create(MovementType.IMHA_BERTARAF).build(
			movement(reason="SON_KULLANMA_TARIHI_GECMIS", document_no="IMHA-1"),
			row(uno="1", lno="L", adt=1, skt="2026-01-01"),
		)

	def test_receipt_by_notification_id(self):
		_, payload = UTSNotificationFactory.create(MovementType.ALMA).build(
			movement(), row(ref_bid="abc", adt=3)
		)
		self.assertEqual(payload, {"VBI": "abc", "ADT": 3})

	def test_destruction_other_reason_needs_description(self):
		s = UTSNotificationFactory.create(MovementType.IMHA_BERTARAF)
		with self.assertRaises(UTSPayloadError):
			s.build(movement(reason="DIGER", document_no="1"), row(uno="1", lno="L", adt=1))
		with self.assertRaises(UTSPayloadError):
			s.build(movement(reason="REVIZYON", document_no="1"), row(uno="1", lno="L", adt=1))
		_, payload = s.build(
			movement(reason="DIGER", other_reason="su baskını", document_no="1"), row(uno="1", lno="L", adt=1)
		)
		self.assertEqual(payload["DGA"], "su baskını")

	def test_hek_type(self):
		_, payload = UTSNotificationFactory.create(MovementType.HEK_ZAYIAT).build(
			movement(hek_type="DOGAL_AFET"), row(uno="2451643000007", lno="250515186001", adt=25)
		)
		self.assertEqual(
			payload, {"UNO": "2451643000007", "LNO": "250515186001", "ADT": 25, "TUR": "DOGAL_AFET"}
		)

	def test_consumer_delivery(self):
		_, payload = UTSNotificationFactory.create(MovementType.TUKETICIYE_VERME).build(
			movement(
				institution_no=7,
				first_name="Ali",
				last_name="Yılmaz",
				tc_identity_no="11223344678",
				identity_type="TC_KIMLIK_NUMARASI_VAR",
				free_sample=0,
			),
			row(uno="1111111110324", lno="250515186001", adt=25),
		)
		self.assertEqual(payload["TUA"], "Ali")
		self.assertEqual(payload["TUS"], "Yılmaz")
		self.assertEqual(payload["TKN"], 11223344678)
		self.assertEqual(payload["KUN"], 7)
		self.assertEqual(payload["TUR"], "TC_KIMLIK_NUMARASI_VAR")

	def test_usage_uses_patient_codes(self):
		_, payload = UTSNotificationFactory.create(MovementType.KULLANIM).build(
			movement(
				first_name="Ayşe", last_name="Kaya", identity_type="KIMLIGI_BELIRSIZ", person_identifier="5"
			),
			row(uno="1", sno="S1"),
		)
		self.assertEqual((payload["HAA"], payload["HAS"]), ("Ayşe", "Kaya"))
		self.assertNotIn("TUA", payload)

	def test_service_provision_is_serial_only_and_contract_numeric(self):
		s = UTSNotificationFactory.create(MovementType.HIZMET_SUNUM)
		with self.assertRaises(UTSPayloadError):
			s.build(movement(institution_no=2, document_no="56"), row(uno="1", lno="L", adt=1))
		_, payload = s.build(
			movement(institution_no=2, document_no="56"), row(uno="1111111110010", sno="seriNo")
		)
		self.assertEqual(payload["BNO"], 56)
		self.assertEqual(payload["KUN"], 2)

	def test_inventory(self):
		_, payload = UTSNotificationFactory.create(MovementType.ENVANTER).build(
			movement(
				manufacturer_institution_no=2081250,
				inventory_date="2018-08-05",
				last_calibration_date="2018-11-05",
				last_maintenance_date="2018-12-05",
			),
			row(uno="9321502013475", sno="112212345678MM9"),
		)
		self.assertEqual(
			payload,
			{
				"UIK": 2081250,
				"UNO": "9321502013475",
				"SNO": "112212345678MM9",
				"ENT": "2018-08-05",
				"KAT": "2018-11-05",
				"SBT": "2018-12-05",
			},
		)

	def test_system_pack_sub_products(self):
		_, payload = UTSNotificationFactory.create(MovementType.URETIM).build(
			movement(),
			row(
				uno="9321502013475",
				sno="112212345678MM9",
				urt="2016-03-02",
				sub_products='[{"UNO": "2451643000038", "SNO": "B8NN12345678999"}, {"UNO": "2451643000007", "LNO": "250515186001", "ADT": 10}]',
			),
		)
		self.assertEqual(payload["SIP"][1], {"UNO": "2451643000007", "LNO": "250515186001", "ADT": 10})

	def test_cancel_payload(self):
		path, payload = UTSNotificationFactory.create(MovementType.VERME).cancel("d273e5e1")
		self.assertEqual((path, payload), ("/UTS/uh/rest/bildirim/verme/iptal", {"BID": "d273e5e1"}))
