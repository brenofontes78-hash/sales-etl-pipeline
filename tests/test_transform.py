import pandas as pd
import pytest

from transform import corrigir_preco, transform_data


def dataframe_valido() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "id_transacao": ["TRN-1", "TRN-2"],
            "data_da_venda": ["22/05/2026", "23/05/2026"],
            "nome_produto": ["Notebook X", "Mouse"],
            "categoria_prod": ["Eletronicos", "Perifericos"],
            "qtd_vendida": ["2", "3"],
            "preco_unitario": ["R$ 1.000,00", "R$ 50,00"],
            "uf_cliente": ["sao paulo", "rj"],
            "id_cliente": ["ID-10", "20"],
            "forma_pagamento": ["Pix", "cc"],
        }
    )


@pytest.mark.parametrize(
    ("entrada", "esperado"),
    [
        ("R$ 1.234,56", 1234.56),
        ("1,234.56", 1234.56),
        ("R$ 1.234", 1234.0),
        ("126,90", 126.9),
        ("115.94", 115.94),
        ("BRL 3.815,60", 3815.60),
        ("nd", None),
        ("", None),
    ],
)
def test_corrigir_preco(entrada, esperado):
    resultado = corrigir_preco(entrada)

    if esperado is None:
        assert pd.isna(resultado)
    else:
        assert resultado == pytest.approx(esperado)


def test_quantidade_negativa_e_descartada():

    df = dataframe_valido()
    df.loc[0, "qtd_vendida"] = "-4"

    resultado = transform_data(df)

    assert len(resultado) == 1
    assert resultado["qtd_vendida"].iloc[0] == 3


def test_quantidade_com_unidade_e_convertida():

    df = dataframe_valido()
    df.loc[0, "qtd_vendida"] = "9 pcs"

    assert transform_data(df)["qtd_vendida"].iloc[0] == 9


def test_quantidade_fracionaria_e_descartada():

    df = dataframe_valido()
    df.loc[0, "qtd_vendida"] = "2,5"

    assert len(transform_data(df)) == 1


def test_data_invalida_e_descartada():

    df = dataframe_valido()
    df.loc[0, "data_da_venda"] = "31/02/2026"

    assert len(transform_data(df)) == 1


def test_data_ambigua_usa_dia_primeiro():

    df = dataframe_valido()
    df.loc[0, "data_da_venda"] = "05/06/2026"

    resultado = transform_data(df)

    assert resultado["data_da_venda"].iloc[0] == pd.Timestamp("2026-06-05")


def test_duplicatas_exatas_sao_removidas():

    df = dataframe_valido()
    df = pd.concat([df, df.iloc[[0]]], ignore_index=True)

    assert len(transform_data(df)) == 2


def test_produtos_sao_padronizados():

    df = dataframe_valido()
    df.loc[0, "nome_produto"] = "NOTEBOOK  X!!"
    df.loc[1, "nome_produto"] = "mouse"

    resultado = transform_data(df)

    assert set(resultado["nome_produto"]) == {"notebook x", "mouse sem fio"}


def test_categoria_ausente_e_preenchida_pelo_produto():

    df = dataframe_valido()
    df = pd.concat([df, df.iloc[[1]]], ignore_index=True)
    df.loc[2, "id_transacao"] = "TRN-3"
    df.loc[2, "categoria_prod"] = None

    resultado = transform_data(df)

    assert set(resultado["categoria_prod"]) == {"eletronicos", "perifericos"}
    assert resultado.loc[resultado["id_transacao"] == "TRN-3", "categoria_prod"].iloc[0] == "perifericos"


def test_uf_e_forma_de_pagamento_sao_padronizadas():

    resultado = transform_data(dataframe_valido())

    assert list(resultado["uf_cliente"]) == ["SP", "RJ"]
    assert list(resultado["forma_pagamento"]) == ["pix", "cartao de credito"]


def test_faturamento_e_calculado():

    resultado = transform_data(dataframe_valido())

    assert list(resultado["faturamento_total"]) == [2000.0, 150.0]


def test_dataframe_vazio_gera_erro():

    with pytest.raises(ValueError, match="vazio"):
        transform_data(dataframe_valido().iloc[0:0])
