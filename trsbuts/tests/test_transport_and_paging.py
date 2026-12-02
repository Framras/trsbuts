from types import SimpleNamespace as NS

from frappe.tests import UnitTestCase

from trsbuts.UTSCommand.CancelNotificationCommand import CancelNotificationCommand
from trsbuts.UTSCommand.SendNotificationCommand import SendNotificationCommand
from trsbuts.UTSCommand.UTSCommandInvoker import UTSCommandInvoker
from trsbuts.UTSMovementState import state_of
from trsbuts.UTSNotificationFactory import UTSNotificationFactory
from trsbuts.UTSOffsetIterator import UTSOffsetIterator
from trsbuts.UTSResponse import UTSError, UTSResponse


class FakeConnection:
	def __init__(self, answers):
		self.answers = list(answers)
		self.calls = []

	def _next(self, path, payload):
		self.calls.append((path, payload))
		answer = self.answers.pop(0)
		if isinstance(answer, Exception):
			raise answer
		return UTSResponse.parse(200, answer).raise_for_error()

	notify = query = _next


class TestResponse(UnitTestCase):
	def test_notification_id_and_messages(self):
		r = UTSResponse.parse(200, '{"SNC": "abc-1", "MSJ": [{"TIP": "UYARI", "MET": "dikkat", "KOD": 5}]}')
		self.assertTrue(r.ok)
		self.assertEqual(r.notification_id, "abc-1")
		self.assertEqual(str(r.warnings[0]), "[5] dikkat")

	def test_error_message_raises(self):
		r = UTSResponse.parse(200, '{"MSJ": [{"TIP": "HATA", "MET": "Ürün bulunamadı", "KOD": "UTS-H001"}]}')
		self.assertFalse(r.ok)
		with self.assertRaises(UTSError) as e:
			r.raise_for_error()
		self.assertEqual(e.exception.codes, ["UTS-H001"])

	def test_http_error_without_body(self):
		with self.assertRaises(UTSError):
			UTSResponse.parse(500, "").raise_for_error()

	def test_plain_json_result(self):
		self.assertEqual(UTSResponse.parse(200, '{"sonuc": 1}').result, {"sonuc": 1})


class TestOffsetIterator(UnitTestCase):
	def test_follows_offsets(self):
		conn = FakeConnection(
			[
				'{"SNC": {"LST": [{"BID": "1"}, {"BID": "2"}], "OFF": "o1"}}',
				'{"SNC": {"LST": [{"BID": "3"}], "OFF": "o2"}}',
			]
		)
		items = list(UTSOffsetIterator(conn, "/x", {"UNO": "1", "LNO": ""}, page_size=2))
		self.assertEqual([i["BID"] for i in items], ["1", "2", "3"])
		self.assertEqual(conn.calls[0][1], {"UNO": "1", "ADT": 2})
		self.assertEqual(conn.calls[1][1], {"UNO": "1", "ADT": 2, "OFF": "o1"})

	def test_page_size_is_capped(self):
		conn = FakeConnection(['{"SNC": {"LST": []}}'])
		list(UTSOffsetIterator(conn, "/x", page_size=5000))
		self.assertEqual(conn.calls[0][1]["ADT"], 500)


def _row(**kw):
	base = dict(
		idx=1,
		status="Bekliyor",
		uts_bid=None,
		message=None,
		uno="1",
		lno="L",
		sno=None,
		udi=None,
		adt=2,
		urt=None,
		skt=None,
		origin_country=None,
		ref_bid=None,
		sub_products=None,
	)
	base.update(kw)
	return NS(**base)


class TestCommands(UnitTestCase):
	def setUp(self):
		self.movement = NS(
			name="UTS-1", posting_date="2026-11-20", institution_no=7, document_no="D1", free_sample=0
		)
		self.strategy = UTSNotificationFactory.create("Verme")

	def test_send_success_and_failure(self):
		ok, bad = _row(idx=1), _row(idx=2)
		conn = FakeConnection(['{"SNC": "bid-1"}', '{"MSJ": [{"TIP": "HATA", "MET": "yok"}]}'])
		invoker = UTSCommandInvoker()
		invoker.add(SendNotificationCommand(self.movement, ok, self.strategy, conn))
		invoker.add(SendNotificationCommand(self.movement, bad, self.strategy, conn))
		invoker.run()
		self.assertEqual((ok.status, ok.uts_bid), ("Gönderildi", "bid-1"))
		self.assertEqual(bad.status, "Hata")
		self.assertEqual(len(invoker.failed), 1)

	def test_sent_rows_are_not_sent_again(self):
		sent = _row(status="Gönderildi", uts_bid="b")
		invoker = UTSCommandInvoker().add(
			SendNotificationCommand(self.movement, sent, self.strategy, FakeConnection([]))
		)
		self.assertEqual(invoker.run(), [])

	def test_payload_error_does_not_call_uts(self):
		conn = FakeConnection([])
		r = _row(uno=None)
		UTSCommandInvoker().add(SendNotificationCommand(self.movement, r, self.strategy, conn)).run()
		self.assertEqual(r.status, "Hata")
		self.assertEqual(conn.calls, [])

	def test_cancel_stops_on_first_error(self):
		a, b = _row(idx=1, status="Gönderildi", uts_bid="a"), _row(idx=2, status="Gönderildi", uts_bid="b")
		conn = FakeConnection([UTSError("alındı, iptal edilemez")])
		invoker = UTSCommandInvoker(stop_on_error=True)
		invoker.add(CancelNotificationCommand(self.movement, a, self.strategy, conn))
		invoker.add(CancelNotificationCommand(self.movement, b, self.strategy, conn))
		invoker.run()
		self.assertEqual(a.status, "Gönderildi")  # failed cancel keeps the row valid
		self.assertEqual(b.status, "Gönderildi")
		self.assertEqual(len(conn.calls), 1)

	def test_state_transitions(self):
		r = _row(status="İptal Edildi")
		self.assertFalse(state_of(r).can_send)
		self.assertFalse(state_of(r).can_cancel)
		self.assertTrue(state_of(_row(status="Hata")).can_send)
