import io
import unittest

from contextlib import redirect_stdout
from unittest.mock import patch

from resource_report import (
    MemorySnapshot,
    ResourceProcess,
    parse_free_output,
    parse_ps_processes,
    parse_top_processes,
    parse_total_cpu_usage,
    resource_status,
    run_resource_report,
)


class ResourceReportTests(unittest.TestCase):
    def test_resource_thresholds(self):
        self.assertEqual(resource_status(79.9), "OK")
        self.assertEqual(resource_status(80.0), "WARNING")
        self.assertEqual(resource_status(89.9), "WARNING")
        self.assertEqual(resource_status(90.0), "CRITICAL")

    def test_free_output_is_parsed(self):
        output = (
            "              total        used        free      "
            "shared  buff/cache   available\n"
            "Mem:      3833122816   493232128  2254192640 "
            "8937472 1318866944 3339890688\n"
            "Swap:     3221221376           0  3221221376\n"
        )

        snapshot = parse_free_output(output)

        self.assertEqual(
            snapshot,
            MemorySnapshot(
                total_bytes=3833122816,
                used_bytes=493232128,
                available_bytes=3339890688,
                swap_total_bytes=3221221376,
                swap_used_bytes=0,
            ),
        )

    def test_cpu_usage_uses_last_top_snapshot(self):
        output = (
            "%Cpu(s): 10.0 us, 0.0 sy, 0.0 ni, "
            "90.0 id, 0.0 wa\n"
            "    PID USER PR NI VIRT RES SHR S "
            "%CPU %MEM TIME+ COMMAND\n"
            "100 root 20 0 1000 500 100 S "
            "1.0 1.0 0:01.00 old\n"
            "%Cpu(s): 20.0 us, 5.0 sy, 0.0 ni, "
            "75.0 id, 0.0 wa\n"
            "    PID USER PR NI VIRT RES SHR S "
            "%CPU %MEM TIME+ COMMAND\n"
            "200 emir 20 0 2000 800 200 R "
            "70.0 2.0 0:02.00 worker\n"
        )

        self.assertEqual(
            parse_total_cpu_usage(output),
            25.0,
        )

        processes = parse_top_processes(output)

        self.assertEqual(len(processes), 1)
        self.assertEqual(processes[0].pid, 200)
        self.assertEqual(
            processes[0].command,
            "worker",
        )

    def test_ps_processes_are_sorted_by_rss(self):
        output = (
            "815 ollama Ssl 0.7 1.5 59492 ollama\n"
            "723 root Ssl 0.0 1.1 41412 firewalld\n"
            "1 root Ss 0.0 0.4 16668 systemd\n"
        )

        processes = parse_ps_processes(
            output,
            limit=2,
        )

        self.assertEqual(
            [process.pid for process in processes],
            [815, 723],
        )
        self.assertEqual(
            processes[0].rss_kib,
            59492,
        )

    @patch("resource_report.collect_resource_data")
    def test_resource_report_is_rendered(
        self,
        collect_resource_data_mock,
    ):
        process = ResourceProcess(
            pid=815,
            user="ollama",
            stat="Ssl",
            cpu_percent=25.0,
            memory_percent=18.0,
            rss_kib=59492,
            command="ollama",
        )

        collect_resource_data_mock.return_value = (
            MemorySnapshot(
                total_bytes=1000,
                used_bytes=850,
                available_bytes=150,
                swap_total_bytes=1000,
                swap_used_bytes=0,
            ),
            92.0,
            [process],
            [process],
        )

        output_buffer = io.StringIO()

        with redirect_stdout(output_buffer):
            result = run_resource_report()

        output = output_buffer.getvalue()

        self.assertEqual(result, 0)
        self.assertIn("CPU kullanımı", output)
        self.assertIn("%92.0 [CRITICAL]", output)
        self.assertIn("%85.0 [WARNING]", output)
        self.assertIn("ollama", output)


if __name__ == "__main__":
    unittest.main()
