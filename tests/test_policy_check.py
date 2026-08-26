import io
import unittest

from contextlib import redirect_stdout
from unittest.mock import patch

import policy_check

from policy_config import CommandPolicyConfig


class PolicyCheckTests(unittest.TestCase):
    @patch("policy_check.write_policy_audit")
    @patch("policy_check.get_current_username")
    @patch("policy_check.load_policy_config")
    def test_blacklisted_user_is_rejected(
        self,
        mock_load_config,
        mock_get_username,
        mock_write_audit,
    ):
        mock_load_config.return_value = CommandPolicyConfig(
            version=1,
            blacklisted_users=frozenset(
                {"restricted-test"}
            ),
        )
        mock_get_username.return_value = "restricted-test"

        output_buffer = io.StringIO()

        with redirect_stdout(output_buffer):
            result = policy_check.main(
                [
                    "reboot",
                    "--config",
                    "policy.json",
                ]
            )

        self.assertEqual(result, 3)
        self.assertIn(
            "REDDEDİLDİ",
            output_buffer.getvalue(),
        )
        mock_write_audit.assert_called_once()

    @patch("policy_check.write_policy_audit")
    @patch("policy_check.get_current_username")
    @patch("policy_check.load_policy_config")
    def test_read_only_action_is_allowed(
        self,
        mock_load_config,
        mock_get_username,
        mock_write_audit,
    ):
        mock_load_config.return_value = CommandPolicyConfig(
            version=1,
            blacklisted_users=frozenset(
                {"restricted-test"}
            ),
        )
        mock_get_username.return_value = "restricted-test"

        output_buffer = io.StringIO()

        with redirect_stdout(output_buffer):
            result = policy_check.main(
                [
                    "disk",
                    "--config",
                    "policy.json",
                ]
            )

        self.assertEqual(result, 0)
        self.assertIn(
            "İZİN VERİLDİ",
            output_buffer.getvalue(),
        )

    @patch("policy_check.write_policy_audit")
    @patch("policy_check.get_current_username")
    @patch("policy_check.load_policy_config")
    def test_sensitive_action_requires_confirmation(
        self,
        mock_load_config,
        mock_get_username,
        mock_write_audit,
    ):
        mock_load_config.return_value = CommandPolicyConfig(
            version=1,
            blacklisted_users=frozenset(),
        )
        mock_get_username.return_value = "emir"

        output_buffer = io.StringIO()

        with redirect_stdout(output_buffer):
            result = policy_check.main(
                [
                    "shutdown",
                    "--config",
                    "policy.json",
                ]
            )

        self.assertEqual(result, 0)
        self.assertIn(
            "Onay      : GEREKLİ",
            output_buffer.getvalue(),
        )

    @patch("policy_check.write_policy_audit")
    @patch("policy_check.get_current_username")
    @patch("policy_check.load_policy_config")
    def test_unknown_action_is_rejected(
        self,
        mock_load_config,
        mock_get_username,
        mock_write_audit,
    ):
        mock_load_config.return_value = CommandPolicyConfig(
            version=1,
            blacklisted_users=frozenset(),
        )
        mock_get_username.return_value = "emir"

        result = policy_check.main(
            [
                "root-shell",
                "--config",
                "policy.json",
            ]
        )

        self.assertEqual(result, 3)


if __name__ == "__main__":
    unittest.main()
