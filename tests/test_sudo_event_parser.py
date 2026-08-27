import unittest

from sudo_event_parser import parse_sudo_message


class SudoEventParserTests(unittest.TestCase):
    def test_allowed_command_is_parsed(self):
        message = (
            "restricted-test : TTY=pts/1 ; "
            "PWD=/home/restricted-test ; "
            "USER=root ; COMMAND=/usr/bin/free -b"
        )

        event = parse_sudo_message(message)

        self.assertIsNotNone(event)
        self.assertEqual(event.username, "restricted-test")
        self.assertEqual(event.target_user, "root")
        self.assertEqual(event.command, "/usr/bin/free -b")
        self.assertEqual(event.tty, "pts/1")
        self.assertEqual(
            event.working_directory,
            "/home/restricted-test",
        )
        self.assertEqual(event.result, "allowed")
        self.assertEqual(event.reason, "")

    def test_denied_command_is_parsed(self):
        message = (
            "restricted-test : command not allowed ; "
            "TTY=pts/1 ; "
            "PWD=/home/restricted-test ; "
            "USER=root ; COMMAND=/usr/bin/id"
        )

        event = parse_sudo_message(message)

        self.assertIsNotNone(event)
        self.assertEqual(event.username, "restricted-test")
        self.assertEqual(event.target_user, "root")
        self.assertEqual(event.command, "/usr/bin/id")
        self.assertEqual(event.result, "denied")
        self.assertEqual(event.reason, "command not allowed")

    def test_pam_session_message_is_ignored(self):
        message = (
            "pam_unix(sudo:session): "
            "session opened for user root(uid=0) "
            "by emir(uid=1000)"
        )

        self.assertIsNone(
            parse_sudo_message(message)
        )

    def test_empty_message_is_ignored(self):
        self.assertIsNone(
            parse_sudo_message("")
        )


if __name__ == "__main__":
    unittest.main()
