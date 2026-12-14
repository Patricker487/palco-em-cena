import unittest
from unittest.mock import patch

from network_discovery import (
    SERVICE_TYPE,
    anunciar_servidor,
    criar_info_servico,
    obter_enderecos_ipv4,
)


class NetworkDiscoveryTests(unittest.TestCase):
    def test_service_announcement_uses_validated_addresses_and_api_path(self):
        info = criar_info_servico(
            5050,
            "Palco-PC",
            ["192.168.1.25", "10.0.0.8"]
        )

        self.assertEqual(info.type, SERVICE_TYPE)
        self.assertEqual(info.port, 5050)
        self.assertEqual(info.properties[b"api"], b"/api/v1")
        self.assertEqual(
            info.addresses,
            [b"\xc0\xa8\x01\x19", b"\x0a\x00\x00\x08"]
        )
        self.assertIn("palco-pc", info.server)

    def test_service_announcement_rejects_non_ipv4_addresses(self):
        with self.assertRaises(ValueError):
            criar_info_servico(5000, "Palco-PC", ["not-an-ip"])

    def test_discovery_requires_a_non_loopback_network_address(self):
        result = (
            2,
            1,
            6,
            "",
            ("127.0.0.1", 0)
        )
        with patch("network_discovery.socket.getaddrinfo", return_value=[result]):
            with self.assertRaisesRegex(OSError, "Nenhum endereço IPv4"):
                obter_enderecos_ipv4()

    def test_announcement_unregisters_and_closes_on_shutdown(self):
        with (
            patch("network_discovery.Zeroconf") as zeroconf_type,
            patch("network_discovery.socket.gethostname", return_value="Palco-PC"),
            patch("network_discovery.obter_enderecos_ipv4", return_value=["192.168.1.25"])
        ):
            advertisement = anunciar_servidor(5000)
            instance = zeroconf_type.return_value

            instance.register_service.assert_called_once()
            advertisement.fechar()
            advertisement.fechar()

            instance.unregister_service.assert_called_once()
            instance.close.assert_called_once()


if __name__ == "__main__":
    unittest.main()
