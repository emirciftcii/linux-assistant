import json
import tempfile
import unittest

from pathlib import Path

from policy_config import (
    PolicyConfigurationError,
    load_policy_config,
)


class PolicyConfigTests(unittest.TestCase):
    def write_config(self, directory, content):
        config_path = Path(directory) / "policy.json"
        config_path.write_text(
            content,
            encoding="utf-8",
        )
        return config_path

    def test_valid_configuration_is_loaded(self):
        with tempfile.TemporaryDirectory() as directory:
            config_path = self.write_config(
                directory,
                json.dumps(
                    {
                        "version": 1,
                        "blacklisted_users": [
                            "restricted-test",
                            "blocked-user",
                        ],
                    }
                ),
            )

            config = load_policy_config(config_path)

            self.assertEqual(config.version, 1)
            self.assertEqual(
                config.blacklisted_users,
                frozenset(
                    {
                        "restricted-test",
                        "blocked-user",
                    }
                ),
            )

    def test_usernames_are_normalized(self):
        with tempfile.TemporaryDirectory() as directory:
            config_path = self.write_config(
                directory,
                json.dumps(
                    {
                        "version": 1,
                        "blacklisted_users": [
                            " Restricted-Test ",
                            "restricted-test",
                        ],
                    }
                ),
            )

            config = load_policy_config(config_path)

            self.assertEqual(
                config.blacklisted_users,
                frozenset({"restricted-test"}),
            )

    def test_invalid_json_is_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            config_path = self.write_config(
                directory,
                "{invalid-json",
            )

            with self.assertRaises(PolicyConfigurationError):
                load_policy_config(config_path)

    def test_unsupported_version_is_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            config_path = self.write_config(
                directory,
                json.dumps(
                    {
                        "version": 99,
                        "blacklisted_users": [],
                    }
                ),
            )

            with self.assertRaises(PolicyConfigurationError):
                load_policy_config(config_path)

    def test_invalid_user_list_is_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            config_path = self.write_config(
                directory,
                json.dumps(
                    {
                        "version": 1,
                        "blacklisted_users": "restricted-test",
                    }
                ),
            )

            with self.assertRaises(PolicyConfigurationError):
                load_policy_config(config_path)


if __name__ == "__main__":
    unittest.main()
