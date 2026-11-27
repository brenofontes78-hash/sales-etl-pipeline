import logging
import re

import numpy as np
import pandas as pd

logger = logging.getLogger(__name__)

MAPA_ESTADOS = {
    "acre": "AC",
    "alagoas": "AL",
    "amapa": "AP",
    "amazonas": "AM",
    "bahia": "BA",
    "ceara": "CE",
    "distrito federal": "DF",
    "espirito santo": "ES",
    "goias": "GO",
    "maranhao": "MA",
    "mato grosso": "MT",
    "mato grosso do sul": "MS",
    "minas gerais": "MG",
    "para": "PA",
    "paraiba": "PB",
    "parana": "PR",
    "pernambuco": "PE",
    "piaui": "PI",
    "rio de janeiro": "RJ",
    "rio grande do norte": "RN",
    "rio grande do sul": "RS",
    "rondonia": "RO",
    "roraima": "RR",
    "santa catarina": "SC",
    "sao paulo": "SP",
    "sergipe": "SE",
    "tocantins": "TO",
}

COLUNAS_TEXTO = ("nome_produto", "categoria_prod", "uf_cliente", "forma_pagamento")

VALORES_AUSENTES = {
    "nd",
    "nan",
    "n/a",
    "na",
    "-",
    "sem preco",
    "sem preço",
}

FORMAS_CREDITO = ("cc", "ccred", "c. créd.", "c. cred.")


def _normalizar_separadores(texto: str) -> str:
    if "," in texto and "." in texto:
        decimal = "," if texto.rfind(",") > texto.rfind(".") else "."
        milhar = "." if decimal == "," else ","
        return texto.replace(milhar, "").replace(decimal, ".")

    if "," in texto:
        return texto.replace(",", ".")

    if texto.count(".") > 1:
        return texto.replace(".", "")

    inteiro, _, fracao = texto.rpartition(".")
    if len(fracao) == 3 and inteiro.isdigit() and len(inteiro) <= 3:
        return inteiro + fracao

    return texto


def corrigir_preco(valor) -> float:
    if pd.isna(valor):
        return np.nan

    texto = str(valor).replace("R$", "").replace("BRL", "").replace("\xa0", " ")
    texto = texto.replace(" ", "").strip()

    if not texto or texto.lower() in VALORES_AUSENTES:
        return np.nan

    try:
        return float(_normalizar_separadores(texto))
    except ValueError:
        return np.nan


def _converter_quantidade(valor) -> float:
    if pd.isna(valor):
        return np.nan

    texto = str(valor).strip().lower().replace(" ", "")
    encontrado = re.match(r"^-?\d+(?:[.,]\d+)?", texto)

    if not encontrado:
        return np.nan

    numero = float(encontrado.group().replace(",", "."))

    return int(numero) if numero.is_integer() else np.nan


def padronizar_texto_base(df: pd.DataFrame) -> pd.DataFrame:
    for coluna in COLUNAS_TEXTO:
        serie = df[coluna].astype("string").str.strip().str.lower()
        serie = serie.str.replace(r"[@_!#$]", "", regex=True)
        df[coluna] = serie.mask(serie.isin(VALORES_AUSENTES))

    return df


def limpar_cadastros(df: pd.DataFrame) -> pd.DataFrame:
    def prefixar(valor):
        if pd.isna(valor):
            return pd.NA
        return valor if valor.startswith("TRN-") else f"TRN-{valor}"

    df["id_transacao"] = df["id_transacao"].astype("string").str.strip().map(prefixar)

    df["id_cliente"] = (
        df["id_cliente"].astype("string").str.strip().str.replace("ID-", "", regex=False)
    )

    return df


def limpar_datas(df: pd.DataFrame) -> pd.DataFrame:
    df["data_da_venda"] = pd.to_datetime(
        df["data_da_venda"], errors="coerce", format="mixed", dayfirst=True
    )

    invalidas = int(df["data_da_venda"].isna().sum())
    if invalidas:
        logger.warning(f"{invalidas} linha(s) com data inválida descartada(s).")

    return df.dropna(subset=["data_da_venda"])


def padronizar_produtos(df: pd.DataFrame) -> pd.DataFrame:
    df["nome_produto"] = df["nome_produto"].replace("tbl3t z", "tablet z")

    regras = (
        (r"mous", "mouse sem fio"),
        (r"phon|smar", "smartphone y"),
        (r"fon|ouvid", "fone de ouvido"),
        (r"tecl|m3c", "teclado mecanico"),
        (r"not|book", "notebook x"),
        (r"moni|tora", "monitor 24"),
        (r"tab", "tablet z"),
    )

    for padrao, nome in regras:
        filtro = df["nome_produto"].str.contains(padrao, na=False, regex=True)
        df.loc[filtro, "nome_produto"] = nome

    df["nome_produto"] = df["nome_produto"].fillna("sem nome")

    referencia = (
        df.dropna(subset=["categoria_prod"])
        .drop_duplicates(subset=["nome_produto"])
        .set_index("nome_produto")["categoria_prod"]
    )

    df["categoria_prod"] = df["categoria_prod"].fillna(df["nome_produto"].map(referencia))
    df["categoria_prod"] = df["categoria_prod"].fillna("nao categorizado")

    return df


def tratar_valores(df: pd.DataFrame) -> pd.DataFrame:
    df["qtd_vendida"] = df["qtd_vendida"].map(_converter_quantidade)

    negativas = int((df["qtd_vendida"] < 0).sum())
    if negativas:
        logger.warning(f"{negativas} linha(s) com quantidade negativa descartada(s).")

    invalidas = int(df["qtd_vendida"].isna().sum())
    if invalidas:
        logger.warning(f"{invalidas} linha(s) com quantidade inválida descartada(s).")

    df = df[df["qtd_vendida"] > 0].copy()
    df["qtd_vendida"] = df["qtd_vendida"].astype(int)

    df["preco_unitario"] = df["preco_unitario"].map(corrigir_preco)

    mediana_produto = df.groupby("nome_produto")["preco_unitario"].transform("median")
    df["preco_unitario"] = df["preco_unitario"].fillna(mediana_produto)

    sem_preco = int(df["preco_unitario"].isna().sum())
    if sem_preco:
        logger.warning(f"{sem_preco} linha(s) sem preço descartada(s).")

    df = df[df["preco_unitario"] > 0].copy()

    df["faturamento_total"] = (df["qtd_vendida"] * df["preco_unitario"]).round(2)

    return df


def limpar_localidade_e_pagamentos(df: pd.DataFrame) -> pd.DataFrame:
    df["uf_cliente"] = df["uf_cliente"].str.replace("-", "", regex=False).str.strip()
    df["uf_cliente"] = df["uf_cliente"].map(
        lambda valor: MAPA_ESTADOS.get(valor, valor).upper() if pd.notna(valor) else valor
    )

    df["forma_pagamento"] = df["forma_pagamento"].replace(
        list(FORMAS_CREDITO), "cartao de credito"
    )
    df["forma_pagamento"] = df["forma_pagamento"].fillna("nao informado")

    return df


def transform_data(data: pd.DataFrame) -> pd.DataFrame:
    if data.empty:
        raise ValueError("DataFrame vazio: nada para transformar.")

    linhas_iniciais = len(data)

    df = data.copy()
    df = df.drop_duplicates()
    duplicatas = linhas_iniciais - len(df)
    if duplicatas:
        logger.info(f"{duplicatas} duplicata(s) exata(s) removida(s).")

    df = padronizar_texto_base(df)
    df = limpar_cadastros(df)
    df = limpar_datas(df)
    df = padronizar_produtos(df)
    df = tratar_valores(df)
    df = limpar_localidade_e_pagamentos(df)

    df = df.reset_index(drop=True)

    logger.info(
        f"Transformação concluída: {linhas_iniciais} linhas de entrada, "
        f"{len(df)} linhas válidas."
    )

    return df
