import inspect
import io
import unittest

from contextlib import redirect_stderr, redirect_stdout
from unittest.mock import patch

from action_context import ActionContext
from action_handlers import ACTION_HANDLERS
from linux_assistant import main, run_natural_language_request


class LinuxAssistantCliTests(unittest.TestCase):
    @patch("linux_assistant.run_action")
    def test_ports_action_dispatches_validated_port_context(
        self,
        run_action_mock,
    ):
        run_action_mock.return_value = 0

        result = main(["ports", "--port", "443"])

        self.assertEqual(result, 0)
        run_action_mock.assert_called_once_with(
            "ports",
            context=ActionContext(port=443),
        )

    @patch("linux_assistant.run_natural_language_request")
    def test_ask_forwards_query_and_no_llm_option(
        self,
        natural_request_mock,
    ):
        natural_request_mock.return_value = 0

        result = main([
            "ask",
            "--no-llm",
            "disk kullanımını göster",
        ])

        self.assertEqual(result, 0)
        natural_request_mock.assert_called_once_with(
            "disk kullanımını göster",
            use_llm=False,
        )

    @patch("linux_assistant.run_action")
    def test_rule_based_ask_routes_and_dispatches_context(
        self,
        run_action_mock,
    ):
        run_action_mock.return_value = 0

        result = run_natural_language_request(
            "disk kullanımını göster",
            use_llm=False,
        )

        self.assertEqual(result, 0)
        run_action_mock.assert_called_once_with(
            "disk",
            context=ActionContext(
                query="disk kullanımını göster",
                port=None,
            ),
        )

    def test_ask_without_query_returns_usage_error(self):
        output_buffer = io.StringIO()

        with redirect_stdout(output_buffer):
            result = main(["ask"])

        self.assertEqual(result, 2)
        self.assertIn(
            "ask komutuyla birlikte bir soru yazmalısınız.",
            output_buffer.getvalue(),
        )

    def test_no_llm_is_rejected_for_non_ask_action(self):
        error_buffer = io.StringIO()

        with redirect_stderr(error_buffer):
            with self.assertRaises(SystemExit) as raised:
                main(["disk", "--no-llm"])

        self.assertEqual(raised.exception.code, 2)
        self.assertIn(
            "--no-llm seçeneği yalnızca ask eylemiyle kullanılabilir.",
            error_buffer.getvalue(),
        )

    def test_port_is_rejected_for_non_ports_action(self):
        error_buffer = io.StringIO()

        with redirect_stderr(error_buffer):
            with self.assertRaises(SystemExit) as raised:
                main(["memory", "--port", "443"])

        self.assertEqual(raised.exception.code, 2)
        self.assertIn(
            "--port seçeneği yalnızca ports eylemiyle kullanılabilir.",
            error_buffer.getvalue(),
        )

    def test_every_registered_handler_accepts_action_context(self):
        context = ActionContext()

        for action, handler in ACTION_HANDLERS.items():
            with self.subTest(action=action):
                inspect.signature(handler).bind(context)


if __name__ == "__main__":
    unittest.main()
