import json
import os
import sqlite3
import sys
import tempfile
import types
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

sys.modules.setdefault("webview", types.SimpleNamespace())
try:
    import requests
except ModuleNotFoundError:
    class _RequestException(Exception):
        pass

    class _HTTPError(_RequestException):
        def __init__(self, response=None):
            super().__init__()
            self.response = response

    requests = types.SimpleNamespace(
        exceptions=types.SimpleNamespace(
            RequestException=_RequestException,
            ConnectionError=_RequestException,
            Timeout=_RequestException,
            HTTPError=_HTTPError,
        )
    )
    sys.modules["requests"] = requests

from cliente_windows import main as windows_client
from cliente_windows.session_security import (
    descriptografar_dado,
    proteger_dado,
)


class ClientSessionTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.database_path = Path(self.temp_dir.name) / "cliente.db"
        self.database_patch = patch.object(
            windows_client,
            "BANCO_LOCAL",
            self.database_path
        )
        self.database_patch.start()
        self.api = windows_client.PalcoAPI()
        self.usuario = {
            "id": 7,
            "nome": "Pessoa Teste",
            "email": "pessoa@example.com",
            "perfil": "professor",
        }

    def tearDown(self):
        self.database_patch.stop()
        self.temp_dir.cleanup()

    def test_windows_protects_session_tokens(self):
        if os.name != "nt":
            self.skipTest("DPAPI está disponível apenas no Windows.")

        token = "token-de-teste"
        session = json.dumps({
            "usuario": self.usuario,
            "token": token,
            "modo": "online"
        }).encode("utf-8")
        protected = proteger_dado(session)

        self.assertNotIn(token.encode("utf-8"), protected)
        self.assertEqual(descriptografar_dado(protected), session)

    def test_restores_offline_session_from_local_cache(self):
        self.api.salvar_cache(
            self.usuario,
            {"turmas": [], "apresentacoes": [], "avaliacoes": []},
            "2026-12-14T12:00:00+00:00"
        )
        self.api.salvar_sessao_local(self.usuario, None, "offline")

        result = self.api.restaurar_sessao()

        self.assertTrue(result["sucesso"])
        self.assertTrue(result["autenticado"])
        self.assertEqual(result["modo"], "offline")
        self.assertEqual(result["usuario"]["id"], 7)
        self.assertEqual(result["sincronizacao"]["dados"]["turmas"], [])

    def test_logout_clears_session_but_preserves_offline_cache(self):
        cache = {
            "turmas": [],
            "apresentacoes": [],
            "avaliacoes": [],
        }
        self.api.salvar_cache(
            self.usuario,
            cache,
            "2026-12-14T12:00:00+00:00"
        )
        self.api.salvar_sessao_local(self.usuario, None, "offline")
        self.api.usuario = self.usuario

        result = self.api.logout()

        self.assertTrue(result["sucesso"])
        self.assertIsNone(self.api.carregar_sessao_local())
        self.assertFalse(self.api.restaurar_sessao()["autenticado"])
        self.assertEqual(self.api.carregar_cache(7)["dados"], cache)

    def test_restores_cached_data_before_background_sync(self):
        token = "token-de-teste"
        cached_data = {
            "turmas": [],
            "apresentacoes": [],
            "avaliacoes": [],
        }
        self.api.salvar_cache(
            self.usuario,
            cached_data,
            "2026-12-13T12:00:00+00:00"
        )
        self.api.salvar_sessao_local(self.usuario, token, "online")
        response = Mock()
        response.json.return_value = {
            "dados": {
                "turmas": [{"id": 1}],
                "apresentacoes": [],
                "avaliacoes": [],
            },
            "sincronizado_em": "2026-12-14T12:00:00+00:00",
        }

        with patch.object(windows_client.requests, "get") as get:
            result = self.api.restaurar_sessao()
        get.assert_not_called()

        self.assertTrue(result["autenticado"])
        self.assertEqual(result["modo"], "offline")
        self.assertTrue(result["sincronizacao"]["pode_sincronizar"])
        self.assertEqual(result["sincronizacao"]["dados"], cached_data)

        with patch.object(windows_client.requests, "get", return_value=response) as get:
            synchronized = self.api.sincronizar()

        self.assertEqual(synchronized["modo"], "online")
        self.assertEqual(synchronized["dados"]["turmas"], [{"id": 1}])
        self.assertEqual(
            get.call_args.kwargs["headers"]["Authorization"],
            f"Bearer {token}"
        )
        connection = sqlite3.connect(self.database_path)
        try:
            saved_token = connection.execute(
                "SELECT sessao_protegida FROM sessao_local WHERE id = 1"
            ).fetchone()[0]
        finally:
            connection.close()
        self.assertNotIn(token.encode("utf-8"), saved_token)
        self.assertNotIn(self.usuario["email"].encode("utf-8"), saved_token)

    def test_first_online_login_creates_cache_without_existing_cache(self):
        login_response = Mock()
        login_response.ok = True
        login_response.json.return_value = {
            "token": "token-primeiro-login",
            "usuario": self.usuario,
        }
        sync_response = Mock()
        sync_response.json.return_value = {
            "usuario": self.usuario,
            "dados": {
                "turmas": [],
                "apresentacoes": [],
                "avaliacoes": [],
                "usuarios": [],
            },
            "sincronizado_em": "2026-12-30T12:00:00+00:00",
        }

        with (
            patch.object(windows_client, "API_URL", "http://127.0.0.1:5000"),
            patch.object(
                windows_client.requests,
                "post",
                return_value=login_response
            ) as post,
            patch.object(
                windows_client.requests,
                "get",
                return_value=sync_response
            ) as get
        ):
            result = self.api.login(self.usuario["email"], "senha-valida")

        self.assertTrue(result["sucesso"])
        self.assertEqual(result["modo"], "online")
        self.assertTrue(result["sincronizacao"]["sucesso"])
        self.assertEqual(
            self.api.carregar_cache(self.usuario["id"])["dados"]["turmas"],
            []
        )
        post.assert_called_once()
        get.assert_called_once()

    def test_first_online_login_opens_app_if_initial_sync_fails(self):
        login_response = Mock()
        login_response.ok = True
        login_response.json.return_value = {
            "token": "token-primeiro-login",
            "usuario": self.usuario,
        }

        with (
            patch.object(windows_client, "API_URL", "http://127.0.0.1:5000"),
            patch.object(
                windows_client.requests,
                "post",
                return_value=login_response
            ),
            patch.object(
                windows_client.requests,
                "get",
                side_effect=windows_client.requests.exceptions.ConnectionError(
                    "sync indisponível"
                )
            )
        ):
            result = self.api.login(self.usuario["email"], "senha-valida")

        self.assertTrue(result["sucesso"])
        self.assertEqual(result["usuario"]["id"], self.usuario["id"])
        self.assertFalse(result["sincronizacao"]["sucesso"])
        self.assertTrue(result["sincronizacao"]["pode_sincronizar"])
        self.assertIn("sync indisponível", result["sincronizacao"]["erro"])
        self.assertIsNone(self.api.carregar_cache(self.usuario["id"]))

    def test_expired_token_restores_cache_and_removes_token(self):
        token = "token-expirado"
        cache = {
            "turmas": [],
            "apresentacoes": [],
            "avaliacoes": [],
        }
        self.api.salvar_cache(
            self.usuario,
            cache,
            "2026-12-14T12:00:00+00:00"
        )
        self.api.salvar_sessao_local(self.usuario, token, "online")
        response = Mock()
        response.raise_for_status.side_effect = requests.exceptions.HTTPError(
            response=Mock(status_code=401)
        )

        restored = self.api.restaurar_sessao()
        self.assertTrue(restored["autenticado"])
        self.assertEqual(restored["modo"], "offline")
        self.assertEqual(self.api.token, token)

        with patch.object(windows_client.requests, "get", return_value=response):
            synchronized = self.api.sincronizar()

        self.assertTrue(synchronized["sucesso"])
        self.assertEqual(synchronized["modo"], "offline")
        self.assertFalse(synchronized["pode_sincronizar"])
        self.assertIsNone(self.api.token)
        self.assertIsNone(self.api.carregar_sessao_local()["token"])


if __name__ == "__main__":
    unittest.main()
