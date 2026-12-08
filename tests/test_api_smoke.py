import unittest

from app import app


class ApiSmokeTests(unittest.TestCase):
    def setUp(self):
        self.client = app.test_client()

    def test_status(self):
        response = self.client.get("/api/v1/status")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json()["status"], "online")

    def test_login_rejects_missing_credentials(self):
        response = self.client.post("/api/v1/auth/login", json={})
        self.assertEqual(response.status_code, 400)

    def test_sync_requires_token(self):
        response = self.client.get("/api/v1/sync")
        self.assertEqual(response.status_code, 401)

    def test_user_creation_requires_token(self):
        response = self.client.post("/api/v1/usuarios", json={
            "nome": "Teste",
            "email": "teste@example.com",
            "perfil": "aluno",
            "senha": "12345678"
        })
        self.assertEqual(response.status_code, 401)

    def test_presentation_creation_requires_token(self):
        response = self.client.post("/api/v1/apresentacoes", json={
            "titulo": "Teste",
            "data": "2026-12-08",
            "participantes": []
        })
        self.assertEqual(response.status_code, 401)

    def test_evaluation_creation_requires_token(self):
        response = self.client.post(
            "/api/v1/apresentacoes/1/avaliacoes",
            json={}
        )
        self.assertEqual(response.status_code, 401)

    def test_evaluation_publication_requires_token(self):
        response = self.client.post("/api/v1/avaliacoes/1/publicar")
        self.assertEqual(response.status_code, 401)


if __name__ == "__main__":
    unittest.main()
