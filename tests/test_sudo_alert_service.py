import json
import tempfile
import unittest

from pathlib import Path

from sudo_alert_service import (
    run_sudo_alert_service,
)
from sudo_journal_source import JournalRecord


class SudoAlertServiceTests(unittest.TestCase):
    def create_config(self, directory):
        config_path = (
            Path(directory)
            / "command_policy.json"
        )

        config_path.write_text(
            json.dumps(
                {
                    "version": 1,
                    "blacklisted_users": [
                        "restricted-test"
                    ],
                }
            ),
            encoding="utf-8",
        )

        return config_path

    def test_first_run_only_initializes_cursor(self):
        with tempfile.TemporaryDirectory() as directory:
            config_path = self.create_config(directory)
            state_path = Path(directory) / "state.json"

            records = [
                JournalRecord(
                    cursor="cursor-1",
                    message="ignored message",
                    timestamp="100",
                ),
                JournalRecord(
                    cursor="cursor-2",
                    message="ignored message",
                    timestamp="200",
                ),
            ]

            written_cursors = []
            notifications = []

            result = run_sudo_alert_service(
                config_path=config_path,
                state_path=state_path,
                record_fetcher=lambda cursor: records,
                notification_writer=notifications.append,
                cursor_reader=lambda path: None,
                cursor_writer=(
                    lambda path, cursor:
                    written_cursors.append(cursor)
                ),
            )

            self.assertEqual(result, 0)
            self.assertEqual(notifications, [])
            self.assertEqual(
                written_cursors,
                ["cursor-2"],
            )

    def test_new_restricted_user_events_are_reported(self):
        with tempfile.TemporaryDirectory() as directory:
            config_path = self.create_config(directory)
            state_path = Path(directory) / "state.json"

            records = [
                JournalRecord(
                    cursor="cursor-2",
                    message=(
                        "restricted-test : TTY=pts/1 ; "
                        "PWD=/home/restricted-test ; "
                        "USER=root ; COMMAND=/usr/bin/free -b"
                    ),
                    timestamp="200",
                ),
                JournalRecord(
                    cursor="cursor-3",
                    message=(
                        "restricted-test : command not allowed ; "
                        "TTY=pts/1 ; "
                        "PWD=/home/restricted-test ; "
                        "USER=root ; COMMAND=/usr/bin/id"
                    ),
                    timestamp="300",
                ),
            ]

            written_cursors = []
            notifications = []

            result = run_sudo_alert_service(
                config_path=config_path,
                state_path=state_path,
                record_fetcher=lambda cursor: records,
                notification_writer=notifications.append,
                cursor_reader=lambda path: "cursor-1",
                cursor_writer=(
                    lambda path, cursor:
                    written_cursors.append(cursor)
                ),
            )

            self.assertEqual(result, 2)
            self.assertEqual(
                len(notifications),
                2,
            )
            self.assertEqual(
                notifications[0].priority,
                "authpriv.notice",
            )
            self.assertEqual(
                notifications[1].priority,
                "authpriv.alert",
            )
            self.assertEqual(
                written_cursors,
                ["cursor-2", "cursor-3"],
            )

    def test_unlisted_user_is_not_reported(self):
        with tempfile.TemporaryDirectory() as directory:
            config_path = self.create_config(directory)
            state_path = Path(directory) / "state.json"

            records = [
                JournalRecord(
                    cursor="cursor-2",
                    message=(
                        "emir : TTY=pts/0 ; "
                        "PWD=/home/emir ; "
                        "USER=root ; COMMAND=/usr/bin/id"
                    ),
                    timestamp="200",
                )
            ]

            written_cursors = []
            notifications = []

            result = run_sudo_alert_service(
                config_path=config_path,
                state_path=state_path,
                record_fetcher=lambda cursor: records,
                notification_writer=notifications.append,
                cursor_reader=lambda path: "cursor-1",
                cursor_writer=(
                    lambda path, cursor:
                    written_cursors.append(cursor)
                ),
            )

            self.assertEqual(result, 0)
            self.assertEqual(notifications, [])
            self.assertEqual(
                written_cursors,
                ["cursor-2"],
            )

    def test_pam_messages_advance_cursor_without_alert(self):
        with tempfile.TemporaryDirectory() as directory:
            config_path = self.create_config(directory)
            state_path = Path(directory) / "state.json"

            records = [
                JournalRecord(
                    cursor="cursor-2",
                    message=(
                        "pam_unix(sudo:session): session "
                        "closed for user root"
                    ),
                    timestamp="200",
                )
            ]

            written_cursors = []
            notifications = []

            result = run_sudo_alert_service(
                config_path=config_path,
                state_path=state_path,
                record_fetcher=lambda cursor: records,
                notification_writer=notifications.append,
                cursor_reader=lambda path: "cursor-1",
                cursor_writer=(
                    lambda path, cursor:
                    written_cursors.append(cursor)
                ),
            )

            self.assertEqual(result, 0)
            self.assertEqual(notifications, [])
            self.assertEqual(
                written_cursors,
                ["cursor-2"],
            )


if __name__ == "__main__":
    unittest.main()
