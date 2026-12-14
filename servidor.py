
import os
import sys
from pathlib import Path

from dotenv import load_dotenv
from zeroconf import Error as ZeroconfError

if getattr(sys, "frozen", False):
    BASE_DIR = Path(sys.executable).resolve().parent
else:
    BASE_DIR = Path(__file__).resolve().parent

ARQUIVO_ENV = BASE_DIR / ".env"
load_dotenv(ARQUIVO_ENV)

if not os.environ.get("SECRET_KEY"):
    raise RuntimeError(
        "SECRET_KEY não encontrada. "
        f"Configure essa variável no arquivo {ARQUIVO_ENV}."
    )

from app import app
from network_discovery import anunciar_servidor
from waitress import serve


def obter_porta(valor):
    try:
        porta = int(valor)
    except (TypeError, ValueError) as erro:
        raise ValueError("PALCO_PORT precisa ser um número entre 1 e 65535.") from erro

    if not 1 <= porta <= 65535:
        raise ValueError("PALCO_PORT precisa ser um número entre 1 e 65535.")

    return porta


def main():
    if len(sys.argv) > 1:
        app.cli.main(args=sys.argv[1:], prog_name=Path(sys.argv[0]).name)
        return

    host = os.environ.get("PALCO_HOST", "0.0.0.0")
    if not host.strip():
        raise ValueError("PALCO_HOST não pode estar vazio.")

    port = obter_porta(os.environ.get("PALCO_PORT", "5000"))
    anuncio = None

    try:
        anuncio = anunciar_servidor(port)
    except (OSError, ZeroconfError) as erro:
        print(
            "Aviso: não foi possível anunciar o servidor para descoberta "
            f"automática no celular: {erro}",
            flush=True
        )

    print("=" * 45)
    print("       SERVIDOR PALCO EM CENA")
    print("=" * 45)
    print(f"Servidor iniciando em {host}:{port}", flush=True)
    if anuncio:
        print(
            "Descoberta automática ativa para celulares na mesma rede Wi-Fi.",
            flush=True
        )
    print("Para encerrar, pressione CTRL + C")
    print("=" * 45)

    try:
        serve(app, host=host, port=port, threads=8)
    except OSError as erro:
        raise SystemExit(
            f"Não foi possível iniciar o servidor em {host}:{port}: {erro}"
        ) from erro
    finally:
        if anuncio:
            anuncio.fechar()


if __name__ == "__main__":
    main()
