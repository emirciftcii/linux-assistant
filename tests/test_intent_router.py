import unittest

from intent_router import route_intent


class IntentRouterTests(unittest.TestCase):

    def test_supported_requests(self):
        test_cases = {
            "disk durumunu göster": "disk",
            "RAM kullanımı nasıl": "memory",
            "başarısız servisleri bul": "services",
            "sistem sağlıklı mı": "health",
            "makine ne kadar süredir açık": "uptime",
        }

        for message, expected_action in test_cases.items():
            with self.subTest(message=message):
                self.assertEqual(
                    route_intent(message),
                    expected_action,
                )

    def test_unknown_request(self):
        self.assertIsNone(route_intent("hava nasıl"))

    def test_case_insensitive_request(self):
        self.assertEqual(
            route_intent("DİSK DURUMUNU GÖSTER"),
            "disk",
        )


if __name__ == "__main__":
    unittest.main()
