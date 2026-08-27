import unittest

from command_policy import evaluate_command_policy


class CommandPolicyTests(unittest.TestCase):
    def setUp(self):
        self.blacklisted_users = {
            "restricted-test",
            "blocked-user",
        }

    def test_blacklisted_user_cannot_delete(self):
        decision = evaluate_command_policy(
            username="restricted-test",
            action="delete",
            blacklisted_users=self.blacklisted_users,
        )

        self.assertFalse(decision.allowed)
        self.assertFalse(decision.requires_confirmation)

    def test_blacklisted_user_cannot_reboot(self):
        decision = evaluate_command_policy(
            username="restricted-test",
            action="reboot",
            blacklisted_users=self.blacklisted_users,
        )

        self.assertFalse(decision.allowed)

    def test_blacklisted_user_cannot_shutdown(self):
        decision = evaluate_command_policy(
            username="restricted-test",
            action="shutdown",
            blacklisted_users=self.blacklisted_users,
        )

        self.assertFalse(decision.allowed)

    def test_blacklisted_user_can_run_read_only_action(self):
        decision = evaluate_command_policy(
            username="restricted-test",
            action="disk",
            blacklisted_users=self.blacklisted_users,
        )

        self.assertTrue(decision.allowed)
        self.assertFalse(decision.requires_confirmation)

    def test_allowed_user_requires_confirmation(self):
        decision = evaluate_command_policy(
            username="emir",
            action="reboot",
            blacklisted_users=self.blacklisted_users,
        )

        self.assertTrue(decision.allowed)
        self.assertTrue(decision.requires_confirmation)

    def test_unknown_action_is_rejected(self):
        decision = evaluate_command_policy(
            username="emir",
            action="root-shell",
            blacklisted_users=self.blacklisted_users,
        )

        self.assertFalse(decision.allowed)

    def test_identifiers_are_case_insensitive(self):
        decision = evaluate_command_policy(
            username=" RESTRICTED-TEST ",
            action=" ReBoot ",
            blacklisted_users=self.blacklisted_users,
        )

        self.assertFalse(decision.allowed)


if __name__ == "__main__":
    unittest.main()
