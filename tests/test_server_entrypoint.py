import unittest
import os

os.environ.setdefault("SECRET_KEY", "test-secret-key-for-server-tests")
from servidor import obter_porta


class ServerEntrypointTests(unittest.TestCase):
    def test_accepts_valid_port(self):
        self.assertEqual(obter_porta("5000"), 5000)
        self.assertEqual(obter_porta("65535"), 65535)

    def test_rejects_non_numeric_port(self):
        with self.assertRaisesRegex(ValueError, "PALCO_PORT"):
            obter_porta("abc")

    def test_rejects_port_outside_valid_range(self):
        for value in ("0", "65536", "-1"):
            with self.subTest(value=value):
                with self.assertRaisesRegex(ValueError, "PALCO_PORT"):
                    obter_porta(value)


if __name__ == "__main__":
    unittest.main()
