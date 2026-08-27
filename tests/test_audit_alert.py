import json
import unittest

from audit_alert import (
    format_admin_alert,
    parse_denied_audit_events,
)


DENIED_EVENT = """
type=PROCTITLE msg=audit(1787814140.137:198): proctitle="/usr/bin/rm -- /srv/protected/test.txt"
type=PATH msg=audit(1787814140.137:198): item=1 name="/srv/protected/test.txt" nametype=DELETE
type=PATH msg=audit(1787814140.137:198): item=0 name="/srv/protected/" nametype=PARENT
type=SYSCALL msg=audit(1787814140.137:198): arch=c000003e syscall=263 success=no exit=-13 uid=1001 comm="rm" exe="/usr/bin/rm" key="linux_assistant_protected"
"""

SUCCESSFUL_EVENT = """
type=PATH msg=audit(1787814150.100:199): item=1 name="/srv/protected/allowed.txt" nametype=DELETE
type=SYSCALL msg=audit(1787814150.100:199): arch=c000003e syscall=263 success=yes exit=0 uid=1000 comm="rm" exe="/usr/bin/rm" key="linux_assistant_protected"
"""


class AuditAlertTests(unittest.TestCase):
    def test_denied_event_is_parsed(self):
        alerts = parse_denied_audit_events(
            DENIED_EVENT,
            expected_key="linux_assistant_protected",
        )

        self.assertEqual(len(alerts), 1)

        alert = alerts[0]

        self.assertEqual(alert.event_id, "198")
        self.assertEqual(alert.uid, "1001")
        self.assertEqual(alert.command, "rm")
        self.assertEqual(alert.executable, "/usr/bin/rm")
        self.assertEqual(
            alert.path,
            "/srv/protected/test.txt",
        )
        self.assertEqual(alert.exit_code, "-13")

    def test_successful_event_is_ignored(self):
        alerts = parse_denied_audit_events(
            SUCCESSFUL_EVENT,
            expected_key="linux_assistant_protected",
        )

        self.assertEqual(alerts, [])

    def test_wrong_key_is_ignored(self):
        alerts = parse_denied_audit_events(
            DENIED_EVENT,
            expected_key="different_key",
        )

        self.assertEqual(alerts, [])

    def test_alert_is_valid_single_line_json(self):
        alert = parse_denied_audit_events(
            DENIED_EVENT,
            expected_key="linux_assistant_protected",
        )[0]

        formatted = format_admin_alert(alert)
        decoded = json.loads(formatted)

        self.assertNotIn("\n", formatted)
        self.assertEqual(
            decoded["event"],
            "protected_data_denied",
        )
        self.assertEqual(decoded["command"], "rm")


if __name__ == "__main__":
    unittest.main()
