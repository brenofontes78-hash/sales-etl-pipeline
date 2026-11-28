# Sales ETL Pipeline

[![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-blue.svg)](https://www.python.org/)
[![Pandas 3.0](https://img.shields.io/badge/pandas-3.0-150458.svg)](https://pandas.pydata.org/)

Pipeline ETL em Python que recebe um CSV de vendas desorganizado, aplica limpeza e padronização com Pandas e carrega o resultado no PostgreSQL.

A origem tem 51.200 linhas com duplicatas, datas em três formatos, preços com separadores inconsistentes, quantidades negativas e nomes de produto fora do padrão. Após o tratamento, 42.855 linhas válidas são gravadas na tabela `dados_vendas`, prontas para consultas SQL e para o dashboard no Power BI.

## Sumário

- [Arquitetura](#arquitetura)
- [Estrutura do repositório](#estrutura-do-repositório)
- [Modelo de dados](#modelo-de-dados)
- [Regras de tratamento](#regras-de-tratamento)
- [Resultados](#resultados)
- [Stack](#stack)
- [Como executar](#como-executar)
- [Testes](#testes)
- [Dashboard](#dashboard)
- [Autor](#autor)

## Arquitetura

```mermaid
flowchart LR
    A[data/raw/vendas_sujas.csv] --> B[Extract<br/>extract.py]
    B --> C[Transform<br/>transform.py]
    C --> D[Load<br/>load.py]
    D --> E[(PostgreSQL<br/>dados_vendas)]
    E --> F[SQL]
    E --> G[Power BI]
```

Cada etapa fica em um módulo próprio dentro de `scripts/`. Os logs são gravados em `logs/pipeline.log` e no terminal. Uma falha é registrada com traceback e interrompe o processo com código de saída diferente de zero.

## Estrutura do repositório

```text
sales-etl-pipeline/
├── data/
│   └── raw/
│       └── vendas_sujas.csv
├── dashboard/
│   ├── dashboard_preview.png
│   └── vendas_projeto.pbix
├── scripts/
│   ├── extract.py
│   ├── transform.py
│   ├── load.py
│   └── main.py
├── sql/
│   └── queries.sql
├── tests/
│   ├── conftest.py
│   ├── test_transform.py
│   ├── test_load.py
│   └── test_main.py
├── .env.example
├── .gitignore
├── pytest.ini
├── requirements.txt
├── requirements-dev.txt
└── run.bat
```

## Modelo de dados

Tabela `dados_vendas` no PostgreSQL:

| Coluna | Tipo | Descrição |
|---|---|---|
| `id_transacao` | `TEXT` | Identificador da venda, com prefixo `TRN-` |
| `data_da_venda` | `TIMESTAMP` | Data da venda |
| `nome_produto` | `TEXT` | Produto padronizado |
| `categoria_prod` | `TEXT` | Categoria do produto |
| `qtd_vendida` | `INTEGER` | Unidades vendidas |
| `preco_unitario` | `DOUBLE PRECISION` | Preço unitário em reais |
| `uf_cliente` | `TEXT` | Sigla do estado do cliente |
| `id_cliente` | `TEXT` | Identificador do cliente |
| `forma_pagamento` | `TEXT` | Forma de pagamento padronizada |
| `faturamento_total` | `DOUBLE PRECISION` | `qtd_vendida × preco_unitario` |

As consultas de análise estão em [`sql/queries.sql`](sql/queries.sql).

## Regras de tratamento

- **Datas:** conversão com `dayfirst=True`, que trata `05/06/2026` como 5 de junho. Datas impossíveis, como `31/02/2026`, são descartadas e registradas no log.
- **Preço:** os separadores são resolvidos por regra determinística. `R$ 1.234,56`, `1,234.56`, `R$ 1.234`, `126,90` e `115.94` resultam no valor correto. Símbolos de moeda e espaços são removidos. Preços ausentes são preenchidos pela mediana do produto.
- **Quantidade:** o sinal é preservado na leitura. Quantidades negativas, fracionárias ou não numéricas são descartadas com log. Sufixos como `9 pcs` são convertidos para `9`.
- **Produto:** texto em caixa baixa, sem caracteres especiais, com variantes unificadas (`mous` → `mouse sem fio`, `not`/`book` → `notebook x`, entre outras). Categoria ausente é herdada de outra linha do mesmo produto.
- **UF:** nome do estado convertido para sigla (`são paulo` → `SP`).
- **Pagamento:** variações de cartão unificadas em `cartao de credito`; valores ausentes viram `nao informado`.
- **Faturamento:** calculado como `qtd_vendida × preco_unitario`, arredondado em duas casas decimais.
- **Duplicatas:** linhas idênticas são removidas antes do tratamento.

## Resultados

Resultado da execução validada com o CSV do projeto:

| Métrica | Valor |
|---|---:|
| Linhas de entrada | 51.200 |
| Duplicatas exatas removidas | 1.200 |
| Datas inválidas descartadas | 2.498 |
| Quantidades negativas descartadas | 2.267 |
| Quantidades inválidas descartadas | 2.380 |
| Linhas válidas carregadas | 42.855 |
| Faixa de quantidade | 1 a 15 |
| Faixa de preço | R$ 108,01 a R$ 3.849,85 |
| Faturamento total | R$ 401.366.899,14 |

## Stack

| Tecnologia | Utilização |
|---|---|
| Python | Desenvolvimento do pipeline |
| Pandas | Limpeza e transformação |
| NumPy | Valores ausentes e tipos numéricos |
| SQLAlchemy | Conexão e carga no PostgreSQL |
| PostgreSQL | Persistência dos dados |
| python-dotenv | Leitura das variáveis de ambiente |
| pytest | Testes automatizados |
| Power BI | Análise e visualização |
| SQL | Consultas analíticas |

As versões estão fixadas em `requirements.txt` e `requirements-dev.txt`.

## Como executar

Pré-requisitos: Python 3.11 ou superior e um banco PostgreSQL acessível.

Instale as dependências:

```bash
pip install -r requirements.txt
```

Copie `.env.example` para `.env` e preencha as variáveis de conexão:

```bash
DB_HOST=localhost
DB_PORT=5432
DB_NAME=nome_do_banco
DB_USER=usuario
DB_PASSWORD=sua_senha
```

Execute o pipeline:

```bash
python scripts/main.py
```

No Windows, `run.bat` executa o mesmo comando a partir da pasta do projeto.

A carga usa `if_exists="replace"` dentro de uma transação: cada execução deixa a tabela com exatamente as linhas daquela carga, sem acumular dados de execuções anteriores.

## Testes

```bash
pip install -r requirements-dev.txt
python -m pytest
```

A suíte cobre as regras de preço, quantidade, data, deduplicação, padronização de produto, UF e pagamento, o cálculo do faturamento, a carga transacional em banco, a validação das variáveis de ambiente e a propagação de falhas no `main`.

```text
27 passed
```

## Dashboard

Dashboard no Power BI construído sobre a tabela `dados_vendas`.

![Dashboard de vendas](dashboard/dashboard_preview.png)

O painel apresenta faturamento, unidades vendidas, ticket médio, evolução no tempo, ranking de produtos, desempenho por estado e formas de pagamento.

## Autor

Breno Fontes
