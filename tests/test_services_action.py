import io
import unittest

from contextlib import redirect_stdout
from unittest.mock import patch

from action_handlers import (
    print_service_statuses,
    show_services,
)


class ServicesActionTests(unittest.TestCase):
    def test_service_statuses_are_formatted(self):
        service_output = (
            "NetworkManager.service loaded active running "
            "Network Manager\n"
            "chronyd.service loaded inactive dead "
            "NTP client/server\n"
            "example.service loaded failed failed "
            "Example Service\n"
            "dnf-makecache.service loaded active exited "
            "DNF makecache\n"
        )

        output_buffer = io.StringIO()

        with redirect_stdout(output_buffer):
            print_service_statuses(service_output)

        output = output_buffer.getvalue()

        self.assertIn("NetworkManager.service", output)
        self.assertIn("chronyd.service", output)
        self.assertIn("example.service", output)
        self.assertIn("ÇALIŞIYOR", output)
        self.assertIn("ÇALIŞMIYOR", output)
        self.assertIn("HATALI", output)
        self.assertIn("Toplam: 4", output)
        self.assertIn("Çalışan: 2", output)
        self.assertIn("Çalışmayan: 1", output)
        self.assertIn("Hatalı: 1", output)

    def test_empty_service_output_is_reported(self):
        output_buffer = io.StringIO()

        with redirect_stdout(output_buffer):
            print_service_statuses("")

        self.assertIn(
            "Listelenecek systemd servisi bulunamadı.",
            output_buffer.getvalue(),
        )

    @patch("action_handlers.execute_command")
    def test_show_services_requests_all_service_units(
        self,
        execute_command_mock,
    ):
        execute_command_mock.return_value = 0

        result = show_services()

        self.assertEqual(result, 0)
        execute_command_mock.assert_called_once_with(
            title="SERVİS DURUMLARI",
            command=[
                "systemctl",
                "list-units",
                "--type=service",
                "--all",
                "--no-legend",
                "--no-pager",
                "--plain",
            ],
            output_formatter=print_service_statuses,
        )


if __name__ == "__main__":
    unittest.main()
