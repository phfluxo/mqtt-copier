"""
Ponto de entrada do MQTT Copier.
Carrega configuração do .env e inicia a cópia entre brokers.
"""

from src.config import load_config, load_dotenv_if_present
from src.copier import run


def main() -> None:
    load_dotenv_if_present()
    config = load_config()
    run(config)


if __name__ == "__main__":
    main()
