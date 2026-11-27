import pandas as pd
import pytest
from sqlalchemy import create_engine, text

from load import load_data, montar_url_conexao


def dataframe_exemplo() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "id_transacao": ["TRN-1", "TRN-2"],
            "qtd_vendida": [1, 2],
        }
    )


def test_carrega_todas_as_linhas(tmp_path):

    engine = create_engine(f"sqlite:///{tmp_path / 'teste.db'}")

    load_data(dataframe_exemplo(), engine=engine)

    with engine.connect() as conexao:
        total = conexao.execute(text("SELECT COUNT(*) FROM dados_vendas")).scalar()

    assert total == 2


def test_recarga_substitui_a_tabela(tmp_path):

    engine = create_engine(f"sqlite:///{tmp_path / 'teste.db'}")

    load_data(dataframe_exemplo(), engine=engine)
    load_data(dataframe_exemplo().head(1), engine=engine)

    with engine.connect() as conexao:
        total = conexao.execute(text("SELECT COUNT(*) FROM dados_vendas")).scalar()

    assert total == 1


def test_dataframe_vazio_gera_erro():

    with pytest.raises(ValueError, match="vazio"):
        load_data(pd.DataFrame())


def test_variaveis_ausentes_geram_erro(monkeypatch):

    for nome in ("DB_HOST", "DB_PORT", "DB_NAME", "DB_USER", "DB_PASSWORD"):
        monkeypatch.delenv(nome, raising=False)

    with pytest.raises(RuntimeError, match="DB_HOST"):
        montar_url_conexao()


def test_url_escapa_caracteres_especiais(monkeypatch):

    monkeypatch.setenv("DB_HOST", "localhost")
    monkeypatch.setenv("DB_PORT", "5432")
    monkeypatch.setenv("DB_NAME", "vendas")
    monkeypatch.setenv("DB_USER", "etl")
    monkeypatch.setenv("DB_PASSWORD", "senha@123/xyz")

    url = montar_url_conexao()

    assert url.drivername == "postgresql+psycopg2"
    assert url.host == "localhost"
    assert url.port == 5432
    assert url.database == "vendas"
    assert url.password == "senha@123/xyz"
