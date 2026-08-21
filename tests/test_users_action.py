import io
import unittest

from contextlib import redirect_stdout

from action_handlers import (
    ACTION_HANDLERS,
    print_bash_users,
    show_users,
)
from intent_router import route_intent


class UsersActionTests(unittest.TestCase):
    def test_users_handler_is_registered(self):
        self.assertIs(
            ACTION_HANDLERS["users"],
            show_users,
        )

    def test_users_intent_is_detected(self):
        requests = [
            "Giriş yapabilen kullanıcıları göster",
            "Oturum açabilen hesapları listele",
            "/bin/bash kullanan kullanıcılar kimler?",
            "Giriş yetkisi olan kullanıcıları göster",
        ]

        for request in requests:
            with self.subTest(request=request):
                self.assertEqual(
                    route_intent(request),
                    "users",
                )

    def test_only_bash_users_are_printed(self):
        passwd_output = (
            "root:x:0:0:root:/root:/bin/bash\n"
            "emir:x:1000:1000:Emir:/home/emir:/bin/bash\n"
            "nginx:x:995:992:Nginx:/var/lib/nginx:/sbin/nologin\n"
            "sync:x:5:0:sync:/sbin:/bin/sync\n"
        )

        output_buffer = io.StringIO()

        with redirect_stdout(output_buffer):
            print_bash_users(passwd_output)

        output = output_buffer.getvalue()

        self.assertIn("root", output)
        self.assertIn("emir", output)
        self.assertNotIn("nginx", output)
        self.assertNotIn("sync", output)

    def test_no_bash_users_message(self):
        passwd_output = (
            "nginx:x:995:992:Nginx:"
            "/var/lib/nginx:/sbin/nologin\n"
        )

        output_buffer = io.StringIO()

        with redirect_stdout(output_buffer):
            print_bash_users(passwd_output)

        self.assertIn(
            "/bin/bash giriş kabuğuna sahip "
            "kullanıcı bulunamadı.",
            output_buffer.getvalue(),
        )


if __name__ == "__main__":
    unittest.main()
