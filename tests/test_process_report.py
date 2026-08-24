import io
import unittest

from contextlib import redirect_stdout
from unittest.mock import patch

from process_report import (
    ProcessInfo,
    collect_process_info,
    parse_ps_output,
    print_process_details,
    process_health,
    process_state_label,
)


class ProcessReportTests(unittest.TestCase):
    def test_ps_output_is_parsed(self):
        output = (
            "815 1 ollama Ssl 2.5 18.4 01:22:30 ollama\n"
            "789 1 root Ss 0.0 0.2 01:24:10 sshd\n"
        )

        processes = parse_ps_output(output)

        self.assertEqual(
            processes,
            [
                ProcessInfo(
                    pid=815,
                    ppid=1,
                    user="ollama",
                    stat="Ssl",
                    cpu_percent=2.5,
                    memory_percent=18.4,
                    elapsed_time="01:22:30",
                    command="ollama",
                ),
                ProcessInfo(
                    pid=789,
                    ppid=1,
                    user="root",
                    stat="Ss",
                    cpu_percent=0.0,
                    memory_percent=0.2,
                    elapsed_time="01:24:10",
                    command="sshd",
                ),
            ],
        )

    def test_process_states_are_interpreted(self):
        self.assertEqual(
            process_state_label("R"),
            "ÇALIŞIYOR",
        )
        self.assertEqual(
            process_state_label("Ssl"),
            "UYKU",
        )
        self.assertEqual(
            process_state_label("D"),
            "I/O BEKLİYOR",
        )
        self.assertEqual(
            process_state_label("Z"),
            "ZOMBIE",
        )

        self.assertEqual(process_health("R"), "OK")
        self.assertEqual(process_health("S"), "OK")
        self.assertEqual(process_health("D"), "WARNING")
        self.assertEqual(process_health("Z"), "WARNING")

    @patch("process_report.subprocess.run")
    def test_processes_are_requested_in_one_command(
        self,
        subprocess_run_mock,
    ):
        subprocess_run_mock.return_value.returncode = 0
        subprocess_run_mock.return_value.stdout = (
            "789 1 root Ss 0.0 0.2 01:24:10 sshd\n"
            "815 1 ollama Ssl 2.5 18.4 01:22:30 ollama\n"
        )
        subprocess_run_mock.return_value.stderr = ""

        processes = collect_process_info(
            [815, 789, 789]
        )

        self.assertEqual(
            sorted(processes),
            [789, 815],
        )

        command = subprocess_run_mock.call_args.args[0]

        self.assertEqual(command[0], "ps")
        self.assertEqual(command[1], "-p")
        self.assertEqual(command[2], "789,815")

    @patch("process_report.collect_process_info")
    def test_process_details_are_printed(
        self,
        collect_process_info_mock,
    ):
        collect_process_info_mock.return_value = {
            815: ProcessInfo(
                pid=815,
                ppid=1,
                user="ollama",
                stat="Ssl",
                cpu_percent=2.5,
                memory_percent=18.4,
                elapsed_time="01:22:30",
                command="ollama",
            )
        }

        output_buffer = io.StringIO()

        with redirect_stdout(output_buffer):
            print_process_details([815])

        output = output_buffer.getvalue()

        self.assertIn("ollama", output)
        self.assertIn("UYKU", output)
        self.assertIn("OK", output)


if __name__ == "__main__":
    unittest.main()
