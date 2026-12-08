
import os
from pathlib import Path

from dotenv import load_dotenv

# Caminho principal do projeto
BASE_DIR = Path(__file__).resolve().parent

# Carrega as configurações do arquivo .env
load_dotenv(BASE_DIR / ".env")

# Verifica se existe uma chave secreta configurada
if not os.environ.get("SECRET_KEY"):
    raise RuntimeError(
        "SECRET_KEY não encontrada. "
        "Configure essa variável no arquivo .env."
    )

# Importa a aplicação Flask
from app import app

# Importa o servidor Waitress
from waitress import serve


if __name__ == "__main__":
    host = os.environ.get("PALCO_HOST", "0.0.0.0")
    port = int(os.environ.get("PALCO_PORT", "5000"))

    print("=" * 45)
    print("       SERVIDOR PALCO EM CENA")
    print("=" * 45)
    print(f"Servidor iniciado na porta {port}")
    print("Para encerrar, pressione CTRL + C")
    print("=" * 45)

    serve(
        app,
        host=host,
        port=port,
        threads=8
    )
