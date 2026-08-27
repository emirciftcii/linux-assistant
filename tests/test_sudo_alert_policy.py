import unittest

from sudo_alert_policy import (
    detect_sensitive_action,
    evaluate_sudo_event,
)
from sudo_event_parser import SudoEvent


BLACKLISTED_USERS = frozenset(
    {"restricted-test"}
)


def create_event(
    username="restricted-test",
    command="/usr/bin/free -b",
    result="allowed",
):
    return SudoEvent(
        username=username,
        target_user="root",
        command=command,
        tty="pts/1",
        working_directory="/home/restricted-test",
        result=result,
        reason=(
            "command not allowed"
            if result == "denied"
            else ""
        ),
    )


class SudoAlertPolicyTests(unittest.TestCase):
    def test_direct_sensitive_commands_are_detected(self):
        cases = [
            ("/usr/bin/rm -f /tmp/example", "delete"),
            ("/usr/sbin/reboot", "reboot"),
            ("/usr/sbin/shutdown -h now", "shutdown"),
            ("/usr/sbin/poweroff", "shutdown"),
            ("/usr/sbin/halt", "shutdown"),
        ]

        for command, expected in cases:
            with self.subTest(command=command):
                self.assertEqual(
                    detect_sensitive_action(command),
                    expected,
                )

    def test_systemctl_power_action_is_detected(self):
        self.assertEqual(
            detect_sensitive_action(
                "/usr/bin/systemctl reboot"
            ),
            "reboot",
        )

    def test_allowed_read_only_command_is_not_alert(self):
        decision = evaluate_sudo_event(
            create_event(),
            BLACKLISTED_USERS,
        )

        self.assertTrue(decision.relevant)
        self.assertFalse(decision.should_alert)
        self.assertEqual(
            decision.event_type,
            "sudo_allowed",
        )
        self.assertEqual(decision.severity, "notice")

    def test_denied_command_is_alert(self):
        decision = evaluate_sudo_event(
            create_event(
                command="/usr/bin/id",
                result="denied",
            ),
            BLACKLISTED_USERS,
        )

        self.assertTrue(decision.relevant)
        self.assertTrue(decision.should_alert)
        self.assertEqual(
            decision.event_type,
            "sudo_denied",
        )
        self.assertEqual(decision.severity, "alert")

    def test_allowed_sensitive_command_is_critical_alert(self):
        decision = evaluate_sudo_event(
            create_event(
                command="/usr/sbin/reboot",
                result="allowed",
            ),
            BLACKLISTED_USERS,
        )

        self.assertTrue(decision.should_alert)
        self.assertEqual(
            decision.event_type,
            "sensitive_sudo_allowed",
        )
        self.assertEqual(
            decision.sensitive_action,
            "reboot",
        )

    def test_unlisted_user_is_ignored(self):
        decision = evaluate_sudo_event(
            create_event(username="emir"),
            BLACKLISTED_USERS,
        )

        self.assertFalse(decision.relevant)
        self.assertFalse(decision.should_alert)
        self.assertEqual(
            decision.event_type,
            "ignored_user",
        )


if __name__ == "__main__":
    unittest.main()
