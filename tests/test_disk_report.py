import io
import unittest

from contextlib import redirect_stdout
from unittest.mock import patch

from disk_report import (
    FilesystemUsage,
    parse_df_output,
    parse_du_output,
    run_disk_report,
    usage_status,
)


class DiskReportTests(unittest.TestCase):
    def test_usage_thresholds(self):
        self.assertEqual(usage_status(79), "OK")
        self.assertEqual(usage_status(80), "WARNING")
        self.assertEqual(usage_status(89), "WARNING")
        self.assertEqual(usage_status(90), "CRITICAL")
        self.assertEqual(usage_status(100), "CRITICAL")

    def test_df_output_is_parsed(self):
        output = (
            "Filesystem 1-blocks Used Available Capacity Mounted on\n"
            "/dev/mapper/rl-root 1000000 850000 150000 85% /\n"
            "/dev/sda1 500000 100000 400000 20% /boot\n"
        )

        filesystems = parse_df_output(output)

        self.assertEqual(len(filesystems), 2)
        self.assertEqual(
            filesystems[0].filesystem,
            "/dev/mapper/rl-root",
        )
        self.assertEqual(
            filesystems[0].usage_percent,
            85,
        )
        self.assertEqual(
            filesystems[0].mountpoint,
            "/",
        )

    def test_du_output_returns_largest_three_entries(self):
        output = (
            "100 /var\n"
            "500 /home\n"
            "300 /usr\n"
            "50 /opt\n"
            "950 /\n"
        )

        entries = parse_du_output(
            output,
            mountpoint="/",
        )

        self.assertEqual(
            entries,
            [
                (500, "/home"),
                (300, "/usr"),
                (100, "/var"),
            ],
        )

    @patch("disk_report.collect_top_entries")
    @patch("disk_report.collect_filesystem_usage")
    def test_warning_triggers_du_analysis(
        self,
        collect_filesystem_usage_mock,
        collect_top_entries_mock,
    ):
        collect_filesystem_usage_mock.return_value = [
            FilesystemUsage(
                filesystem="/dev/mapper/rl-root",
                total_bytes=1000,
                used_bytes=850,
                available_bytes=150,
                usage_percent=85,
                mountpoint="/",
            )
        ]
        collect_top_entries_mock.return_value = (
            [
                (500, "/home"),
                (300, "/usr"),
                (100, "/var"),
            ],
            None,
        )

        output_buffer = io.StringIO()

        with redirect_stdout(output_buffer):
            result = run_disk_report()

        output = output_buffer.getvalue()

        self.assertEqual(result, 0)
        self.assertIn("WARNING", output)
        self.assertIn("/home", output)
        collect_top_entries_mock.assert_called_once_with("/")

    @patch("disk_report.collect_top_entries")
    @patch("disk_report.collect_filesystem_usage")
    def test_critical_usage_triggers_du_analysis(
        self,
        collect_filesystem_usage_mock,
        collect_top_entries_mock,
    ):
        collect_filesystem_usage_mock.return_value = [
            FilesystemUsage(
                filesystem="/dev/mapper/rl-root",
                total_bytes=1000,
                used_bytes=900,
                available_bytes=100,
                usage_percent=90,
                mountpoint="/",
            )
        ]
        collect_top_entries_mock.return_value = (
            [
                (600, "/var"),
                (200, "/home"),
                (100, "/usr"),
            ],
            None,
        )

        output_buffer = io.StringIO()

        with redirect_stdout(output_buffer):
            result = run_disk_report()

        output = output_buffer.getvalue()

        self.assertEqual(result, 0)
        self.assertIn("CRITICAL", output)
        self.assertIn("%90", output)
        self.assertIn("/var", output)
        collect_top_entries_mock.assert_called_once_with("/")

    @patch("disk_report.collect_top_entries")
    @patch("disk_report.collect_filesystem_usage")
    def test_normal_usage_does_not_trigger_du(
        self,
        collect_filesystem_usage_mock,
        collect_top_entries_mock,
    ):
        collect_filesystem_usage_mock.return_value = [
            FilesystemUsage(
                filesystem="/dev/mapper/rl-root",
                total_bytes=1000,
                used_bytes=500,
                available_bytes=500,
                usage_percent=50,
                mountpoint="/",
            )
        ]

        output_buffer = io.StringIO()

        with redirect_stdout(output_buffer):
            result = run_disk_report()

        self.assertEqual(result, 0)
        collect_top_entries_mock.assert_not_called()


if __name__ == "__main__":
    unittest.main()
