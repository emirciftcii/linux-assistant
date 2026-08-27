import subprocess
import tempfile
import unittest

from pathlib import Path
from unittest.mock import Mock

from audit_notifier import (
    AuditNotifierError,
    notify_new_alerts,
    run_ausearch,
)


DENIED_EVENT = """
type=PATH msg=audit(1787814140.137:198): item=1 name="/srv/protected/test.txt" nametype=DELETE
type=SYSCALL msg=audit(1787814140.137:198): syscall=263 success=no exit=-13 uid=1001 comm="rm" exe="/usr/bin/rm" key="linux_assistant_protected"
"""


class AuditNotifierTests(unittest.TestCase):
    def test_new_event_is_notified_once(self):
        with tempfile.TemporaryDirectory() as directory:
            state_path = Path(directory) / "state.json"
            notifications = []

            first_count = notify_new_alerts(
                DENIED_EVENT,
                state_path,
                notifier=notifications.append,
            )

            second_count = notify_new_alerts(
                DENIED_EVENT,
                state_path,
                notifier=notifications.append,
            )

            self.assertEqual(first_count, 1)
            self.assertEqual(second_count, 0)
            self.assertEqual(len(notifications), 1)

    def test_failed_notification_is_not_marked_seen(self):
        with tempfile.TemporaryDirectory() as directory:
            state_path = Path(directory) / "state.json"

            def failing_notifier(alert):
                raise AuditNotifierError(
                    "notification failed"
                )

            with self.assertRaises(AuditNotifierError):
                notify_new_alerts(
                    DENIED_EVENT,
                    state_path,
                    notifier=failing_notifier,
                )

            notifications = []

            result = notify_new_alerts(
                DENIED_EVENT,
                state_path,
                notifier=notifications.append,
            )

            self.assertEqual(result, 1)
            self.assertEqual(len(notifications), 1)

    def test_ausearch_uses_fixed_command_without_shell(self):
        runner = Mock(
            return_value=subprocess.CompletedProcess(
                args=[],
                returncode=0,
                stdout=DENIED_EVENT,
                stderr="",
            )
        )

        output = run_ausearch(runner=runner)

        self.assertEqual(output, DENIED_EVENT)

        command = runner.call_args.args[0]

        self.assertEqual(command[0], "ausearch")
        self.assertIn("--raw", command)
        self.assertFalse(
            runner.call_args.kwargs.get(
                "shell",
                False,
            )
        )

    def test_no_matches_is_empty_output(self):
        runner = Mock(
            return_value=subprocess.CompletedProcess(
                args=[],
                returncode=1,
                stdout="<no matches>\n",
                stderr="",
            )
        )

        self.assertEqual(
            run_ausearch(runner=runner),
            "",
        )


if __name__ == "__main__":
    unittest.main()
