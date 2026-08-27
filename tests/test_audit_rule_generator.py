import unittest

from types import SimpleNamespace

from audit_rule_generator import (
    AuditRuleGenerationError,
    normalize_protected_directory,
    render_audit_rules,
)


class AuditRuleGeneratorTests(unittest.TestCase):
    def resolver(self, username):
        accounts = {
            "restricted-test": 1001,
            "blocked-user": 1050,
        }

        if username not in accounts:
            raise KeyError(username)

        return SimpleNamespace(
            pw_uid=accounts[username]
        )

    def test_rules_are_generated_for_users(self):
        output = render_audit_rules(
            usernames=[
                "restricted-test",
                "blocked-user",
            ],
            protected_directories=[
                "/srv/linux-assistant-protected",
            ],
            resolver=self.resolver,
        )

        self.assertIn("-F uid=1001", output)
        self.assertIn("-F uid=1050", output)
        self.assertIn(
            "-F dir=/srv/linux-assistant-protected",
            output,
        )
        self.assertIn("arch=b64", output)
        self.assertIn("arch=b32", output)

    def test_unknown_user_is_rejected(self):
        with self.assertRaises(
            AuditRuleGenerationError
        ):
            render_audit_rules(
                usernames=["missing-user"],
                protected_directories=["/srv/protected"],
                resolver=self.resolver,
            )

    def test_relative_directory_is_rejected(self):
        with self.assertRaises(
            AuditRuleGenerationError
        ):
            normalize_protected_directory(
                "srv/protected"
            )

    def test_root_directory_is_rejected(self):
        with self.assertRaises(
            AuditRuleGenerationError
        ):
            normalize_protected_directory("/")

    def test_whitespace_in_path_is_rejected(self):
        with self.assertRaises(
            AuditRuleGenerationError
        ):
            normalize_protected_directory(
                "/srv/protected data"
            )

    def test_duplicate_directories_are_removed(self):
        output = render_audit_rules(
            usernames=["restricted-test"],
            protected_directories=[
                "/srv/protected/",
                "/srv/protected",
            ],
            resolver=self.resolver,
        )

        self.assertEqual(
            output.count(
                "# Protected directory: /srv/protected"
            ),
            1,
        )


if __name__ == "__main__":
    unittest.main()
