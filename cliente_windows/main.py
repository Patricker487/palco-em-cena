
import os
import json
import sqlite3
import sys
from contextlib import contextmanager
from pathlib import Path
from datetime import datetime, timezone

import requests
import webview

from werkzeug.security import (
    generate_password_hash,
    check_password_hash
)
if __package__:
    from .session_security import descriptografar_dado, proteger_dado
else:
    from session_security import descriptografar_dado, proteger_dado


# ==================================================
# CAMINHOS E CONFIGURAÇÕES
# ==================================================

BASE_DIR = Path(__file__).resolve().parent
INTERFACE_DIR = BASE_DIR / "interface"
ARQUIVO_HTML = INTERFACE_DIR / "index.html"

if getattr(sys, "frozen", False):
    DATA_DIR = Path(
        os.environ.get(
            "LOCALAPPDATA",
            Path.home() / "AppData" / "Local"
        )
    ) / "PalcoEmCena" / "ClienteWindows"
else:
    DATA_DIR = BASE_DIR

DATA_DIR.mkdir(parents=True, exist_ok=True)
BANCO_LOCAL = DATA_DIR / "dados_locais.db"

API_URL = os.environ.get(
    "PALCO_API_URL",
    "http://127.0.0.1:5000"
).rstrip("/")


# ==================================================
# CLIENTE DA API E BANCO LOCAL
# ==================================================

class PalcoAPI:

    def __init__(self):
        self.token = None
        self.usuario = None
        self.modo = None

        self.criar_banco()

    # --------------------------------------------------
    # CONEXÃO COM SQLITE
    # --------------------------------------------------

    @contextmanager
    def conectar_banco(self):
        conexao = sqlite3.connect(BANCO_LOCAL)
        conexao.row_factory = sqlite3.Row
        try:
            with conexao:
                yield conexao
        finally:
            conexao.close()

    # --------------------------------------------------
    # CRIAR BANCO SQLITE
    # --------------------------------------------------

    def criar_banco(self):

        with self.conectar_banco() as conexao:

            conexao.execute("""
                CREATE TABLE IF NOT EXISTS sincronizacao (
                    usuario_id TEXT PRIMARY KEY,
                    perfil TEXT NOT NULL,
                    usuario_json TEXT NOT NULL,
                    dados_json TEXT NOT NULL,
                    sincronizado_em TEXT NOT NULL
                )
            """)

            conexao.execute("""
                CREATE TABLE IF NOT EXISTS contas_offline (
                    usuario_id TEXT PRIMARY KEY,
                    email TEXT NOT NULL UNIQUE,
                    senha_hash TEXT NOT NULL,
                    usuario_json TEXT NOT NULL,
                    criado_em TEXT NOT NULL
                )
            """)

            conexao.execute("""
                CREATE TABLE IF NOT EXISTS sessao_local (
                    id INTEGER PRIMARY KEY CHECK (id = 1),
                    sessao_protegida BLOB NOT NULL
                )
            """)

    def salvar_sessao_local(self, usuario, token, modo):
        usuario_id = str(usuario.get("id", ""))
        if not usuario_id:
            raise ValueError("Usuário sem ID para salvar a sessão.")

        sessao = json.dumps({
            "usuario": usuario,
            "token": token,
            "modo": modo
        }, ensure_ascii=False).encode("utf-8")
        sessao_protegida = proteger_dado(sessao)
        with self.conectar_banco() as conexao:
            conexao.execute("""
                INSERT OR REPLACE INTO sessao_local (id, sessao_protegida)
                VALUES (1, ?)
            """, (sessao_protegida,))

    def carregar_sessao_local(self):
        with self.conectar_banco() as conexao:
            registro = conexao.execute("""
                SELECT sessao_protegida
                FROM sessao_local
                WHERE id = 1
            """).fetchone()

        if registro is None:
            return None

        try:
            sessao = json.loads(
                descriptografar_dado(
                    bytes(registro["sessao_protegida"])
                ).decode("utf-8")
            )
        except (TypeError, ValueError, UnicodeDecodeError) as erro:
            raise OSError("A sessão local salva está inválida.") from erro

        if not isinstance(sessao, dict):
            raise OSError("A sessão local salva está inválida.")

        usuario = sessao.get("usuario")
        if not isinstance(usuario, dict) or not usuario.get("id"):
            raise OSError("A sessão local não contém um usuário válido.")
        token = sessao.get("token")
        if token is not None and not isinstance(token, str):
            raise OSError("O token da sessão local está inválido.")

        return {
            "usuario": usuario,
            "token": token,
            "modo": sessao.get("modo")
        }

    def limpar_sessao_local(self):
        with self.conectar_banco() as conexao:
            conexao.execute("DELETE FROM sessao_local WHERE id = 1")

    # --------------------------------------------------
    # CADASTRAR AUTENTICAÇÃO OFFLINE
    # --------------------------------------------------

    def salvar_conta_offline(self, usuario, email, senha):

        usuario_id = str(usuario.get("id", ""))

        if not usuario_id:
            raise ValueError("Usuário sem ID.")

        # Hash local independente do hash do servidor.
        # A senha original não é armazenada.
        senha_hash = generate_password_hash(
            senha,
            method="scrypt:32768:8:1"
        )

        usuario_json = json.dumps(
            usuario,
            ensure_ascii=False
        )

        criado_em = datetime.now(
            timezone.utc
        ).isoformat()

        with self.conectar_banco() as conexao:

            # Se o e-mail já pertencer a outro ID local,
            # não substituímos silenciosamente essa conta.
            existente = conexao.execute("""
                SELECT usuario_id
                FROM contas_offline
                WHERE email = ?
            """, (email.lower(),)).fetchone()

            if existente and existente["usuario_id"] != usuario_id:
                conexao.execute("""
                    DELETE FROM contas_offline
                    WHERE email = ?
                """, (email.lower(),))

            conexao.execute("""
                INSERT OR REPLACE INTO contas_offline
                (
                    usuario_id,
                    email,
                    senha_hash,
                    usuario_json,
                    criado_em
                )
                VALUES (?, ?, ?, ?, ?)
            """, (
                usuario_id,
                email.lower(),
                senha_hash,
                usuario_json,
                criado_em
            ))

    # --------------------------------------------------
    # LOCALIZAR CONTA OFFLINE
    # --------------------------------------------------

    def buscar_conta_offline(self, email):

        with self.conectar_banco() as conexao:

            registro = conexao.execute("""
                SELECT *
                FROM contas_offline
                WHERE email = ?
            """, (email.lower(),)).fetchone()

        if registro is None:
            return None

        return dict(registro)

    # --------------------------------------------------
    # SALVAR SINCRONIZAÇÃO
    # --------------------------------------------------

    def salvar_cache(self, usuario, dados, sincronizado_em):

        usuario_id = str(usuario.get("id", ""))

        if not usuario_id:
            raise ValueError(
                "A API não retornou o ID do usuário."
            )

        with self.conectar_banco() as conexao:

            conexao.execute("""
                INSERT OR REPLACE INTO sincronizacao
                (
                    usuario_id,
                    perfil,
                    usuario_json,
                    dados_json,
                    sincronizado_em
                )
                VALUES (?, ?, ?, ?, ?)
            """, (
                usuario_id,
                usuario.get("perfil", ""),
                json.dumps(usuario, ensure_ascii=False),
                json.dumps(dados, ensure_ascii=False),
                sincronizado_em
            ))

    # --------------------------------------------------
    # LER CACHE LOCAL
    # --------------------------------------------------

    def carregar_cache(self, usuario_id):

        with self.conectar_banco() as conexao:

            registro = conexao.execute("""
                SELECT *
                FROM sincronizacao
                WHERE usuario_id = ?
            """, (str(usuario_id),)).fetchone()

        if registro is None:
            return None

        return {
            "usuario": json.loads(registro["usuario_json"]),
            "dados": json.loads(registro["dados_json"]),
            "sincronizado_em": registro["sincronizado_em"]
        }

    # --------------------------------------------------
    # SINCRONIZAR COM O SERVIDOR
    # --------------------------------------------------

    def sincronizar(self):

        if not self.usuario:
            return {
                "sucesso": False,
                "erro": "Nenhum usuário autenticado."
            }

        # Se estiver offline, apenas apresenta o cache.
        if not self.token:

            cache = self.carregar_cache(
                self.usuario.get("id")
            )

            if cache:
                return {
                    "sucesso": True,
                    "modo": "offline",
                    "aviso": "Exibindo dados locais.",
                    "sincronizado_em": cache["sincronizado_em"],
                    "dados": cache["dados"],
                    "pode_sincronizar": False
                }

            return {
                "sucesso": False,
                "modo": "sem_cache",
                "erro": "Não existem dados sincronizados.",
                "dados": {},
                "pode_sincronizar": False
            }

        try:

            resposta = requests.get(
                f"{API_URL}/api/v1/sync",
                headers={
                    "Authorization": f"Bearer {self.token}"
                },
                timeout=20
            )

            resposta.raise_for_status()

            resultado = resposta.json()

            dados = resultado.get("dados")

            if not isinstance(dados, dict):
                raise ValueError(
                    "A resposta da API não contém os dados esperados."
                )

            usuario_id = str(self.usuario.get("id", ""))

            if not usuario_id:
                raise ValueError("Usuário sem ID.")

            sincronizado_em = resultado.get(
                "sincronizado_em",
                datetime.now(timezone.utc).isoformat()
            )

            self.salvar_cache(
                self.usuario,
                dados,
                sincronizado_em
            )
            self.modo = "online"
            self.salvar_sessao_local(self.usuario, self.token, self.modo)

            return {
                "sucesso": True,
                "modo": "online",
                "sincronizado_em": sincronizado_em,
                "dados": dados,
                "pode_sincronizar": True
            }

        except (
            requests.exceptions.RequestException,
            ValueError
        ) as erro:

            if (
                isinstance(erro, requests.exceptions.HTTPError)
                and erro.response is not None
                and erro.response.status_code == 401
            ):
                self.token = None

            self.modo = "offline"
            self.salvar_sessao_local(self.usuario, self.token, self.modo)
            cache = self.carregar_cache(
                self.usuario.get("id")
            )

            if cache:

                return {
                    "sucesso": True,
                    "modo": "offline",
                    "aviso": (
                        "Não foi possível atualizar os dados. "
                        "Exibindo a última sincronização local."
                    ),
                    "sincronizado_em": cache["sincronizado_em"],
                    "dados": cache["dados"],
                    "pode_sincronizar": bool(self.token)
                }

            return {
                "sucesso": False,
                "modo": "sem_cache",
                "erro": (
                    "A autenticação foi concluída, mas a sincronização falhou: "
                    f"{erro}"
                ),
                "pode_sincronizar": bool(self.token),
                "dados": {
                    "turmas": [],
                    "apresentacoes": [],
                    "avaliacoes": []
                }
            }

    # --------------------------------------------------
    # LOGIN ONLINE
    # --------------------------------------------------

    def login_online(self, email, senha):

        resposta = requests.post(
            f"{API_URL}/api/v1/auth/login",
            json={
                "email": email,
                "password": senha
            },
            timeout=10
        )

        try:
            dados = resposta.json()
        except ValueError:
            dados = {}

        if not resposta.ok:
            return {
                "sucesso": False,
                "erro": dados.get(
                    "erro",
                    dados.get(
                        "mensagem",
                        "E-mail ou senha inválidos."
                    )
                )
            }

        token = dados.get("token")
        usuario = dados.get(
            "usuario",
            dados.get("user")
        )

        if not token or not usuario:
            return {
                "sucesso": False,
                "erro": (
                    "A API não retornou os dados "
                    "esperados do usuário."
                )
            }

        # Registra a autenticação local após o servidor
        # confirmar que as credenciais são válidas.
        self.salvar_conta_offline(
            usuario,
            email,
            senha
        )

        self.token = token
        self.usuario = usuario
        self.modo = "online"

        resultado_sync = self.sincronizar()

        return {
            "sucesso": True,
            "modo": self.modo,
            "usuario": {
                "id": usuario.get("id"),
                "nome": usuario.get("nome", "Usuário"),
                "perfil": usuario.get("perfil", "")
            },
            "sincronizacao": resultado_sync
        }

    # --------------------------------------------------
    # LOGIN OFFLINE
    # --------------------------------------------------

    def login_offline(self, email, senha):

        conta = self.buscar_conta_offline(email)

        if not conta:
            return {
                "sucesso": False,
                "erro": (
                    "Esta conta ainda não foi cadastrada "
                    "neste dispositivo. Faça o primeiro "
                    "login com conexão ao servidor."
                )
            }

        # Verifica a senha usando o hash local.
        try:
            senha_valida = check_password_hash(
                conta["senha_hash"],
                senha
            )
        except (ValueError, TypeError):
            senha_valida = False

        if not senha_valida:
            return {
                "sucesso": False,
                "erro": "E-mail ou senha inválidos."
            }

        cache = self.carregar_cache(
            conta["usuario_id"]
        )

        if not cache:
            return {
                "sucesso": False,
                "erro": (
                    "Não existem dados sincronizados "
                    "para esta conta."
                )
            }

        self.token = None
        self.usuario = cache["usuario"]
        self.modo = "offline"

        try:
            self.salvar_sessao_local(self.usuario, self.token, self.modo)
        except (OSError, sqlite3.Error, ValueError) as erro:
            self.token = None
            self.usuario = None
            self.modo = None
            return {
                "sucesso": False,
                "erro": f"Não foi possível salvar a sessão local: {erro}"
            }

        return {
            "sucesso": True,
            "modo": "offline",
            "usuario": {
                "id": self.usuario.get("id"),
                "nome": self.usuario.get("nome", "Usuário"),
                "perfil": self.usuario.get("perfil", "")
            },
            "sincronizacao": {
                "sucesso": True,
                "modo": "offline",
                "aviso": (
                    "Você está utilizando os dados "
                    "da última sincronização."
                ),
                "sincronizado_em": cache["sincronizado_em"],
                "dados": cache["dados"],
                "pode_sincronizar": False
            }
        }

    def restaurar_sessao(self):
        try:
            sessao = self.carregar_sessao_local()
        except (OSError, sqlite3.Error) as erro:
            return {
                "sucesso": False,
                "autenticado": False,
                "erro": f"Não foi possível restaurar a sessão local: {erro}"
            }

        if sessao is None:
            return {
                "sucesso": True,
                "autenticado": False
            }

        self.usuario = sessao["usuario"]
        self.token = sessao["token"]
        self.modo = "offline"
        try:
            cache = self.carregar_cache(self.usuario.get("id"))
        except (OSError, sqlite3.Error, ValueError) as erro:
            return {
                "sucesso": False,
                "autenticado": False,
                "erro": f"Não foi possível carregar os dados locais: {erro}"
            }

        if cache is None:
            return {
                "sucesso": False,
                "autenticado": False,
                "erro": "Não existem dados locais para restaurar a sessão."
            }

        sincronizacao = {
            "sucesso": True,
            "modo": "offline",
            "aviso": (
                "Dados locais carregados. Atualizando do servidor..."
                if self.token
                else "Você está utilizando os dados da última sincronização."
            ),
            "sincronizado_em": cache["sincronizado_em"],
            "dados": cache["dados"],
            "pode_sincronizar": bool(self.token)
        }

        return {
            "sucesso": True,
            "autenticado": True,
            "modo": self.modo,
            "usuario": {
                "id": self.usuario.get("id"),
                "nome": self.usuario.get("nome", "Usuário"),
                "perfil": self.usuario.get("perfil", "")
            },
            "sincronizacao": sincronizacao
        }

    # --------------------------------------------------
    # LOGIN PRINCIPAL
    # --------------------------------------------------

    def login(self, email, senha):

        email = str(email or "").strip().lower()
        senha = str(senha or "")

        if not email or not senha:
            return {
                "sucesso": False,
                "erro": "Informe o e-mail e a senha."
            }

        try:

            # Primeiro tenta autenticar no servidor.
            return self.login_online(email, senha)

        except requests.exceptions.ConnectionError:

            # Se não conseguir conectar, tenta autenticação local.
            return self.login_offline(email, senha)

        except requests.exceptions.Timeout:

            return self.login_offline(email, senha)

        except requests.exceptions.RequestException:

            return {
                "sucesso": False,
                "erro": "Erro de comunicação com o servidor."
            }

        except (OSError, ValueError, sqlite3.Error) as erro:
            return {
                "sucesso": False,
                "erro": f"Erro ao processar o login: {erro}"
            }

    # --------------------------------------------------
    # ESCRITA VIA API
    # --------------------------------------------------

    def _exigir_online(self):
        if not self.usuario or not self.token:
            return {
                "sucesso": False,
                "offline": True,
                "erro": "Esta operação não está disponível no modo offline."
            }
        return None

    def _requisição_escrita(self, metodo, caminho, dados=None):
        bloqueio = self._exigir_online()
        if bloqueio:
            return bloqueio

        try:
            resposta = requests.request(
                metodo,
                f"{API_URL}{caminho}",
                headers={
                    "Authorization": f"Bearer {self.token}"
                },
                json=dados,
                timeout=20
            )

            try:
                resultado = resposta.json()
            except ValueError:
                resultado = {}

            if not resposta.ok:
                return {
                    "sucesso": False,
                    "erro": resultado.get(
                        "erro",
                        "Não foi possível concluir a operação."
                    )
                }

            resultado["sucesso"] = True
            return resultado

        except requests.exceptions.ConnectionError:
            return {
                "sucesso": False,
                "offline": True,
                "erro": "O servidor está indisponível. A operação não foi enviada."
            }
        except requests.exceptions.Timeout:
            return {
                "sucesso": False,
                "offline": True,
                "erro": "Tempo de conexão excedido. Tente novamente."
            }
        except requests.exceptions.RequestException as erro:
            return {
                "sucesso": False,
                "erro": f"Erro de comunicação com o servidor: {erro}"
            }

    def listar_usuarios(self, termo=""):
        resultado = self._requisição_escrita(
            "GET",
            f"/api/v1/usuarios?q={requests.utils.quote(str(termo).strip())}"
        )
        if resultado.get("sucesso"):
            resultado["usuarios"] = resultado.get("usuarios", [])
        return resultado

    def criar_usuario(self, dados):
        return self._requisição_escrita(
            "POST",
            "/api/v1/usuarios",
            dados
        )

    def editar_usuario(self, usuario_id, dados):
        return self._requisição_escrita(
            "PUT",
            f"/api/v1/usuarios/{int(usuario_id)}",
            dados
        )

    def alternar_status_usuario(self, usuario_id):
        return self._requisição_escrita(
            "POST",
            f"/api/v1/usuarios/{int(usuario_id)}/alternar-status"
        )

    def criar_apresentacao(self, dados):
        return self._requisição_escrita(
            "POST",
            "/api/v1/apresentacoes",
            dados
        )

    def criar_avaliacao(self, apresentacao_id, dados):
        return self._requisição_escrita(
            "POST",
            f"/api/v1/apresentacoes/{int(apresentacao_id)}/avaliacoes",
            dados
        )

    def publicar_avaliacao(self, avaliacao_id):
        return self._requisição_escrita(
            "POST",
            f"/api/v1/avaliacoes/{int(avaliacao_id)}/publicar"
        )

    # --------------------------------------------------
    # SAIR DA CONTA
    # --------------------------------------------------

    def logout(self):

        # Não apagamos o cache nem a conta offline.
        # O usuário poderá entrar novamente sem internet.

        try:
            self.limpar_sessao_local()
        except sqlite3.Error as erro:
            return {
                "sucesso": False,
                "erro": f"Não foi possível encerrar a sessão local: {erro}"
            }

        self.token = None
        self.usuario = None
        self.modo = None

        return {
            "sucesso": True
        }

    # --------------------------------------------------
    # LIMPAR DADOS LOCAIS EXPLICITAMENTE
    # --------------------------------------------------

    def limpar_dados_locais(self):

        if self.usuario:
            usuario_id = str(self.usuario.get("id", ""))
        else:
            usuario_id = None

        if not usuario_id:
            return {
                "sucesso": False,
                "erro": "Nenhuma conta selecionada."
            }

        with self.conectar_banco() as conexao:

            conexao.execute("""
                DELETE FROM sincronizacao
                WHERE usuario_id = ?
            """, (usuario_id,))

            conexao.execute("""
                DELETE FROM contas_offline
                WHERE usuario_id = ?
            """, (usuario_id,))

        return {
            "sucesso": True
        }


# ==================================================
# INICIALIZAÇÃO DO APLICATIVO
# ==================================================

if __name__ == "__main__":

    if not ARQUIVO_HTML.exists():
        raise FileNotFoundError(
            f"Interface não encontrada: {ARQUIVO_HTML}"
        )

    api = PalcoAPI()

    webview.create_window(
        title="Palco em Cena",
        url=ARQUIVO_HTML.as_uri(),
        js_api=api,
        width=1200,
        height=800,
        min_size=(900, 650),
        background_color="#f5f5f5"
    )

    webview.start(debug=False)
