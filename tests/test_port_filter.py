import io
import unittest

from contextlib import redirect_stdout
from unittest.mock import patch

from port_filter import (
    PortFilterError,
    extract_port_number,
    validate_port_number,
)
from port_report import (
    TcpListener,
    run_port_report,
)


class PortFilterTests(unittest.TestCase):
    def test_port_is_extracted_from_queries(self):
        cases = {
            "Port 22 dinleniyor mu?": 22,
            "11434 portunu hangi process kullanıyor?": 11434,
            "22 numaralı portu göster": 22,
            "Port numarası 8080": 8080,
        }

        for query, expected in cases.items():
            with self.subTest(query=query):
                self.assertEqual(
                    extract_port_number(query),
                    expected,
                )

    def test_query_without_port_returns_none(self):
        self.assertIsNone(
            extract_port_number(
                "Dinleyen bütün portları göster"
            )
        )

    def test_invalid_ports_are_rejected(self):
        for port in (0, 65536, 70000):
            with self.subTest(port=port):
                with self.assertRaises(PortFilterError):
                    validate_port_number(port)

    @patch("port_report.print_process_details")
    @patch("port_report.collect_tcp_listeners")
    def test_report_filters_requested_port(
        self,
        collect_tcp_listeners_mock,
        print_process_details_mock,
    ):
        collect_tcp_listeners_mock.return_value = [
            TcpListener(
                address="0.0.0.0",
                port=22,
                pid=789,
                process_name="sshd",
            ),
            TcpListener(
                address="0.0.0.0",
                port=80,
                pid=900,
                process_name="httpd",
            ),
        ]

        output_buffer = io.StringIO()

        with redirect_stdout(output_buffer):
            result = run_port_report(
                port_filter=22
            )

        output = output_buffer.getvalue()

        self.assertEqual(result, 0)
        self.assertIn("0.0.0.0:22", output)
        self.assertNotIn("0.0.0.0:80", output)
        print_process_details_mock.assert_called_once_with(
            [789]
        )

    @patch("port_report.print_process_details")
    @patch("port_report.collect_tcp_listeners")
    def test_missing_port_is_reported(
        self,
        collect_tcp_listeners_mock,
        print_process_details_mock,
    ):
        collect_tcp_listeners_mock.return_value = [
            TcpListener(
                address="0.0.0.0",
                port=22,
            )
        ]

        output_buffer = io.StringIO()

        with redirect_stdout(output_buffer):
            result = run_port_report(
                port_filter=8080
            )

        self.assertEqual(result, 0)
        self.assertIn(
            "TCP/8080 portunda dinleyen "
            "bir socket bulunamadı.",
            output_buffer.getvalue(),
        )
        print_process_details_mock.assert_not_called()


if __name__ == "__main__":
    unittest.main()
