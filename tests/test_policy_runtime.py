import subprocess
import unittest

from unittest.mock import Mock, patch

from command_policy import PolicyDecision
from policy_audit import (
    PolicyAuditError,
    format_policy_event,
    write_policy_audit,
)
from policy_identity import (
    UserIdentityError,
    get_current_username,
)


class PolicyIdentityTests(unittest.TestCase):
    @patch("policy_identity.pwd.getpwuid")
    def test_username_is_resolved_from_uid(self, mock_getpwuid):
        mock_getpwuid.return_value.pw_name = "emir"

        username = get_current_username(uid=1000)

        self.assertEqual(username, "emir")
        mock_getpwuid.assert_called_once_with(1000)

    @patch("policy_identity.pwd.getpwuid")
    def test_unknown_uid_is_rejected(self, mock_getpwuid):
        mock_getpwuid.side_effect = KeyError

        with self.assertRaises(UserIdentityError):
            get_current_username(uid=99999)


class PolicyAuditTests(unittest.TestCase):
    def create_decision(self, allowed=False):
        return PolicyDecision(
            allowed=allowed,
            requires_confirmation=False,
            username="restricted-test",
            action="reboot",
            reason="Kullanıcı engellendi.",
        )

    def test_denied_decision_is_logged_as_warning(self):
        runner = Mock(
            return_value=subprocess.CompletedProcess(
                args=[],
                returncode=0,
                stdout="",
                stderr="",
            )
        )

        write_policy_audit(
            self.create_decision(),
            runner=runner,
        )

        command = runner.call_args.args[0]

        self.assertIn("authpriv.warning", command)
        self.assertIn("linux-assistant-policy", command)
        self.assertFalse(runner.call_args.kwargs.get("shell", False))

    def test_log_values_are_single_line(self):
        decision = PolicyDecision(
            allowed=False,
            requires_confirmation=False,
            username="restricted\nadmin",
            action="shutdown",
            reason="Birinci satır\nİkinci satır",
        )

        event = format_policy_event(decision)

        self.assertNotIn("\n", event)
        self.assertIn("restricted admin", event)

    def test_logger_failure_is_reported(self):
        runner = Mock(
            return_value=subprocess.CompletedProcess(
                args=[],
                returncode=1,
                stdout="",
                stderr="journal unavailable",
            )
        )

        with self.assertRaises(PolicyAuditError):
            write_policy_audit(
                self.create_decision(),
                runner=runner,
            )


if __name__ == "__main__":
    unittest.main()
