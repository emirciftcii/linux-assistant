import json
import tempfile
import unittest

from pathlib import Path

from sudo_journal_source import (
    build_journal_command,
    parse_journal_json_line,
    read_journal_cursor,
    write_journal_cursor,
)


class SudoJournalSourceTests(unittest.TestCase):
    def test_journal_json_line_is_parsed(self):
        line = json.dumps(
            {
                "__CURSOR": "cursor-123",
                "__REALTIME_TIMESTAMP": "1787823032636000",
                "MESSAGE": (
                    "restricted-test : command not allowed ; "
                    "TTY=pts/1 ; PWD=/home/restricted-test ; "
                    "USER=root ; COMMAND=/usr/bin/id"
                ),
            }
        )

        record = parse_journal_json_line(line)

        self.assertIsNotNone(record)
        self.assertEqual(record.cursor, "cursor-123")
        self.assertEqual(
            record.timestamp,
            "1787823032636000",
        )
        self.assertIn(
            "COMMAND=/usr/bin/id",
            record.message,
        )

    def test_invalid_json_is_ignored(self):
        self.assertIsNone(
            parse_journal_json_line("not-json")
        )

    def test_initial_command_reads_only_latest_record(self):
        command = build_journal_command(None)

        self.assertIn("--lines=1", command)
        self.assertNotIn("--after-cursor", command)

    def test_cursor_command_reads_new_records(self):
        command = build_journal_command("cursor-123")

        self.assertIn("--after-cursor", command)
        self.assertIn("cursor-123", command)
        self.assertNotIn("--lines=1", command)

    def test_cursor_round_trip(self):
        with tempfile.TemporaryDirectory() as directory:
            state_path = (
                Path(directory)
                / "sudo-alert-state.json"
            )

            self.assertIsNone(
                read_journal_cursor(state_path)
            )

            write_journal_cursor(
                state_path,
                "cursor-456",
            )

            self.assertEqual(
                read_journal_cursor(state_path),
                "cursor-456",
            )


if __name__ == "__main__":
    unittest.main()
