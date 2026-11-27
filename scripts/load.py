import logging
import os

from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.engine import URL

logger = logging.getLogger(__name__)

load_dotenv()

VARIAVEIS_OBRIGATORIAS = ("DB_HOST", "DB_PORT", "DB_NAME", "DB_USER", "DB_PASSWORD")


def montar_url_conexao() -> URL:

    ausentes = [nome for nome in VARIAVEIS_OBRIGATORIAS if not os.getenv(nome)]

    if ausentes:
        raise RuntimeError("Variáveis ausentes no .env: " + ", ".join(ausentes))

    return URL.create(
        drivername="postgresql+psycopg2",
        username=os.getenv("DB_USER"),
        password=os.getenv("DB_PASSWORD"),
        host=os.getenv("DB_HOST"),
        port=int(os.getenv("DB_PORT")),
        database=os.getenv("DB_NAME"),
    )


def load_data(data, engine=None) -> None:

    if data is None or data.empty:
        raise ValueError("DataFrame vazio: nada para carregar.")

    engine_proprio = engine is None

    if engine_proprio:
        engine = create_engine(montar_url_conexao(), pool_pre_ping=True)

    try:
        with engine.begin() as conexao:
            data.to_sql(
                name="dados_vendas",
                con=conexao,
                if_exists="replace",
                index=False,
                chunksize=1000,
            )

        logger.info(f"Carregamento concluído: {len(data)} linhas em dados_vendas.")

    except Exception:
        logger.exception("Falha no carregamento para o PostgreSQL.")
        raise

    finally:
        if engine_proprio:
            engine.dispose()
