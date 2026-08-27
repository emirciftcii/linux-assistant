import unittest

from types import SimpleNamespace

from policy_consistency import (
    evaluate_policy_consistency,
    get_system_policy_state,
)


class PolicyConsistencyTests(unittest.TestCase):
    def test_matching_lists_are_consistent(self):
        report = evaluate_policy_consistency(
            blacklisted_users={"restricted-test"},
            restricted_group_members={"restricted-test"},
            existing_users={"restricted-test", "emir"},
        )

        self.assertTrue(report.is_consistent)
        self.assertEqual(
            report.missing_from_restricted_group,
            frozenset(),
        )
        self.assertEqual(
            report.missing_from_blacklist,
            frozenset(),
        )

    def test_blacklisted_user_missing_from_group(self):
        report = evaluate_policy_consistency(
            blacklisted_users={"restricted-test"},
            restricted_group_members=set(),
            existing_users={"restricted-test"},
        )

        self.assertFalse(report.is_consistent)
        self.assertEqual(
            report.missing_from_restricted_group,
            frozenset({"restricted-test"}),
        )

    def test_group_member_missing_from_blacklist(self):
        report = evaluate_policy_consistency(
            blacklisted_users=set(),
            restricted_group_members={"restricted-test"},
            existing_users={"restricted-test"},
        )

        self.assertFalse(report.is_consistent)
        self.assertEqual(
            report.missing_from_blacklist,
            frozenset({"restricted-test"}),
        )

    def test_unknown_blacklisted_user_is_reported(self):
        report = evaluate_policy_consistency(
            blacklisted_users={"missing-user"},
            restricted_group_members=set(),
            existing_users={"emir"},
        )

        self.assertFalse(report.is_consistent)
        self.assertEqual(
            report.unknown_blacklisted_users,
            frozenset({"missing-user"}),
        )

    def test_primary_and_supplementary_members_are_found(self):
        group_entry = SimpleNamespace(
            gr_gid=1002,
            gr_mem=["supplementary-user"],
        )

        accounts = [
            SimpleNamespace(
                pw_name="primary-user",
                pw_gid=1002,
            ),
            SimpleNamespace(
                pw_name="supplementary-user",
                pw_gid=1000,
            ),
            SimpleNamespace(
                pw_name="unrelated-user",
                pw_gid=1000,
            ),
        ]

        members, existing_users = get_system_policy_state(
            "restricted_ops",
            group_lookup=lambda name: group_entry,
            account_enumerator=lambda: accounts,
        )

        self.assertEqual(
            members,
            frozenset(
                {
                    "primary-user",
                    "supplementary-user",
                }
            ),
        )

        self.assertIn(
            "unrelated-user",
            existing_users,
        )


if __name__ == "__main__":
    unittest.main()
