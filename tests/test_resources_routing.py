import unittest

from unittest.mock import patch

from action_context import ActionContext
from action_handlers import (
    ACTION_HANDLERS,
    run_action,
    show_resources,
)
from intent_router import route_intent
from safety_guard import is_mutating_request


class ResourcesRoutingTests(unittest.TestCase):
    def test_resources_handler_is_registered(self):
        self.assertIs(
            ACTION_HANDLERS["resources"],
            show_resources,
        )

    @patch("action_handlers.run_resource_report")
    def test_resources_action_is_dispatched_with_context(
        self,
        run_resource_report_mock,
    ):
        run_resource_report_mock.return_value = 0
        context = ActionContext(query="Kaynak kullanımını göster")

        result = run_action("resources", context=context)

        self.assertEqual(result, 0)
        run_resource_report_mock.assert_called_once_with()

    def test_resource_requests_are_detected(self):
        requests = [
            "En çok kaynak kullanan 5 processi göster",
            "CPU kullanan processleri listele",
            "En çok RAM kullanan süreçler hangileri?",
            "Sistem kaynak özetini göster",
            "Top processleri göster",
        ]

        for request in requests:
            with self.subTest(request=request):
                self.assertEqual(
                    route_intent(request),
                    "resources",
                )
                self.assertFalse(
                    is_mutating_request(request)
                )

    def test_memory_request_remains_memory(self):
        requests = [
            "RAM kullanımını kontrol et",
            "Ne kadar kullanılabilir bellek var?",
        ]

        for request in requests:
            with self.subTest(request=request):
                self.assertEqual(
                    route_intent(request),
                    "memory",
                )

    def test_process_mutations_are_rejected(self):
        requests = [
            "PID 815'i sonlandır",
            "Ollama processini öldür",
            "kill 815",
        ]

        for request in requests:
            with self.subTest(request=request):
                self.assertTrue(
                    is_mutating_request(request)
                )


if __name__ == "__main__":
    unittest.main()
