import json
import unittest

from sudo_event_notifier import build_sudo_notification


BLACKLISTED_USERS = frozenset(
    {"restricted-test"}
)


class SudoEventNotifierTests(unittest.TestCase):
    def test_allowed_command_creates_notice(self):
        message = (
            "restricted-test : TTY=pts/1 ; "
            "PWD=/home/restricted-test ; "
            "USER=root ; COMMAND=/usr/bin/free -b"
        )

        notification = build_sudo_notification(
            message,
            BLACKLISTED_USERS,
            timestamp="2026-08-27T14:47:07+03:00",
            cursor="cursor-1",
        )

        self.assertIsNotNone(notification)
        self.assertEqual(
            notification.priority,
            "authpriv.notice",
        )

        payload = json.loads(notification.payload)

        self.assertEqual(
            payload["event"],
            "sudo_allowed",
        )
        self.assertEqual(
            payload["user"],
            "restricted-test",
        )
        self.assertEqual(
            payload["command"],
            "/usr/bin/free -b",
        )
        self.assertEqual(
            payload["journal_cursor"],
            "cursor-1",
        )

    def test_denied_command_creates_alert(self):
        message = (
            "restricted-test : command not allowed ; "
            "TTY=pts/1 ; "
            "PWD=/home/restricted-test ; "
            "USER=root ; COMMAND=/usr/bin/id"
        )

        notification = build_sudo_notification(
            message,
            BLACKLISTED_USERS,
        )

        self.assertIsNotNone(notification)
        self.assertEqual(
            notification.priority,
            "authpriv.alert",
        )

        payload = json.loads(notification.payload)

        self.assertEqual(
            payload["event"],
            "sudo_denied",
        )
        self.assertEqual(
            payload["result"],
            "denied",
        )

    def test_allowed_sensitive_command_creates_alert(self):
        message = (
            "restricted-test : TTY=pts/1 ; "
            "PWD=/home/restricted-test ; "
            "USER=root ; COMMAND=/usr/sbin/reboot"
        )

        notification = build_sudo_notification(
            message,
            BLACKLISTED_USERS,
        )

        self.assertIsNotNone(notification)
        self.assertEqual(
            notification.priority,
            "authpriv.alert",
        )

        payload = json.loads(notification.payload)

        self.assertEqual(
            payload["event"],
            "sensitive_sudo_allowed",
        )
        self.assertEqual(
            payload["sensitive_action"],
            "reboot",
        )

    def test_non_blacklisted_user_is_ignored(self):
        message = (
            "emir : TTY=pts/0 ; "
            "PWD=/home/emir ; "
            "USER=root ; COMMAND=/usr/bin/id"
        )

        self.assertIsNone(
            build_sudo_notification(
                message,
                BLACKLISTED_USERS,
            )
        )

    def test_pam_message_is_ignored(self):
        message = (
            "pam_unix(sudo:session): "
            "session opened for user root(uid=0) "
            "by restricted-test(uid=1001)"
        )

        self.assertIsNone(
            build_sudo_notification(
                message,
                BLACKLISTED_USERS,
            )
        )


if __name__ == "__main__":
    unittest.main()
