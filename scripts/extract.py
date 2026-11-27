import logging
from pathlib import Path

import pandas as pd

logger = logging.getLogger(__name__)

PROJECT_ROOT = Path(__file__).resolve().parent.parent
ARQUIVO_PADRAO = PROJECT_ROOT / "data" / "raw" / "vendas_sujas.csv"


def extract_data(caminho: Path | str | None = None) -> pd.DataFrame:

    arquivo = Path(caminho) if caminho is not None else ARQUIVO_PADRAO

    if not arquivo.is_file():
        raise FileNotFoundError(f"CSV não encontrado: {arquivo}")

    data = pd.read_csv(arquivo)

    logger.info(f"Extração concluída: {len(data)} linhas de {arquivo.name}.")

    return data
