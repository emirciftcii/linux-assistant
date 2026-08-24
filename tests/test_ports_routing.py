import unittest

from action_handlers import (
    ACTION_HANDLERS,
    show_ports,
)
from intent_router import route_intent
from safety_guard import is_mutating_request


class PortsRoutingTests(unittest.TestCase):
    def test_ports_handler_is_registered(self):
        self.assertIs(
            ACTION_HANDLERS["ports"],
            show_ports,
        )

    def test_read_only_port_requests_are_detected(self):
        requests = [
            "Dinleyen portları göster",
            "Açık TCP portlarını kontrol et",
            "Port 80 dinleniyor mu?",
            "Ağ soketlerini listele",
            "Listening ports",
        ]

        for request in requests:
            with self.subTest(request=request):
                self.assertEqual(
                    route_intent(request),
                    "ports",
                )
                self.assertFalse(
                    is_mutating_request(request)
                )

    def test_mutating_port_requests_are_rejected(self):
        requests = [
            "Port 80'i aç",
            "SSH portunu kapat",
            "Portu açabilir misin?",
        ]

        for request in requests:
            with self.subTest(request=request):
                self.assertTrue(
                    is_mutating_request(request)
                )

    def test_open_port_question_is_not_mutating(self):
        self.assertFalse(
            is_mutating_request(
                "Port 80 açık mı?"
            )
        )


if __name__ == "__main__":
    unittest.main()
