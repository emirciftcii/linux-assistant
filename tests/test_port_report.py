import io
import unittest

from contextlib import redirect_stdout
from unittest.mock import patch

from port_report import (
    PortAssessment,
    TcpListener,
    assess_listener,
    listener_scope,
    parse_ss_output,
    run_port_report,
)


class PortReportTests(unittest.TestCase):
    def test_ss_output_is_parsed(self):
        output = (
            "LISTEN 0 4096 127.0.0.1:11434 0.0.0.0:* "
            'users:(("ollama",pid=842,fd=3))\n'
            "LISTEN 0 128 0.0.0.0:22 0.0.0.0:* "
            'users:(("sshd",pid=731,fd=3))\n'
            "LISTEN 0 128 [::]:22 [::]:*\n"
        )

        listeners = parse_ss_output(output)

        self.assertEqual(
            listeners,
            [
                TcpListener(
                    address="127.0.0.1",
                    port=11434,
                    pid=842,
                    process_name="ollama",
                ),
                TcpListener(
                    address="0.0.0.0",
                    port=22,
                    pid=731,
                    process_name="sshd",
                ),
                TcpListener(
                    address="::",
                    port=22,
                ),
            ],
        )

    def test_listener_scopes(self):
        self.assertEqual(
            listener_scope("127.0.0.1"),
            "YEREL",
        )
        self.assertEqual(
            listener_scope("0.0.0.0"),
            "TÜM IPv4",
        )
        self.assertEqual(
            listener_scope("::"),
            "TÜM IPv6",
        )
        self.assertEqual(
            listener_scope("192.168.1.10"),
            "AĞ",
        )

    def test_local_ollama_is_allowed(self):
        assessment = assess_listener(
            TcpListener("127.0.0.1", 11434)
        )

        self.assertEqual(
            assessment,
            PortAssessment(
                status="OK",
                policy="YEREL",
                explanation="Ollama API",
            ),
        )

    def test_network_ollama_is_critical(self):
        assessment = assess_listener(
            TcpListener("0.0.0.0", 11434)
        )

        self.assertEqual(
            assessment.status,
            "CRITICAL",
        )
        self.assertEqual(
            assessment.policy,
            "LOCAL-ONLY İHLALİ",
        )

    def test_network_http_is_warning(self):
        assessment = assess_listener(
            TcpListener("0.0.0.0", 80)
        )

        self.assertEqual(
            assessment.status,
            "WARNING",
        )
        self.assertEqual(
            assessment.policy,
            "ŞİFRESİZ PROTOKOL",
        )

    def test_unknown_network_port_is_warning(self):
        assessment = assess_listener(
            TcpListener("192.168.1.10", 8088)
        )

        self.assertEqual(
            assessment.status,
            "WARNING",
        )
        self.assertEqual(
            assessment.policy,
            "TANIMSIZ",
        )

    @patch("port_report.collect_tcp_listeners")
    def test_report_contains_summary(
        self,
        collect_tcp_listeners_mock,
    ):
        collect_tcp_listeners_mock.return_value = [
            TcpListener("127.0.0.1", 11434),
            TcpListener("0.0.0.0", 22),
            TcpListener("0.0.0.0", 80),
        ]

        output_buffer = io.StringIO()

        with redirect_stdout(output_buffer):
            result = run_port_report()

        output = output_buffer.getvalue()

        self.assertEqual(result, 0)
        self.assertIn("Toplam: 3", output)
        self.assertIn("OK: 2", output)
        self.assertIn("Warning: 1", output)
        self.assertIn("Critical: 0", output)


if __name__ == "__main__":
    unittest.main()
