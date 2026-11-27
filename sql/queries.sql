-- Consultas de exemplo sobre a tabela dados_vendas.

-- Todos os registros.
SELECT *
FROM dados_vendas;

-- Vendas por estado.
SELECT
    uf_cliente,
    COUNT(*) AS total_vendas
FROM dados_vendas
GROUP BY uf_cliente
ORDER BY total_vendas DESC;

-- Faturamento por categoria.
SELECT
    categoria_prod,
    COUNT(*)            AS vendas,
    SUM(qtd_vendida)    AS unidades,
    SUM(faturamento_total) AS faturamento
FROM dados_vendas
GROUP BY categoria_prod
ORDER BY faturamento DESC;

-- Ticket médio por venda.
SELECT
    ROUND(AVG(faturamento_total), 2) AS ticket_medio
FROM dados_vendas;

-- Produtos mais vendidos por quantidade.
SELECT
    nome_produto,
    SUM(qtd_vendida) AS quantidade
FROM dados_vendas
GROUP BY nome_produto
ORDER BY quantidade DESC;

-- Faturamento por forma de pagamento.
SELECT
    forma_pagamento,
    COUNT(*)               AS vendas,
    SUM(faturamento_total) AS faturamento
FROM dados_vendas
GROUP BY forma_pagamento
ORDER BY faturamento DESC;

-- Faturamento diário.
SELECT
    DATE(data_da_venda)    AS dia,
    SUM(faturamento_total) AS faturamento,
    SUM(qtd_vendida)       AS unidades
FROM dados_vendas
GROUP BY dia
ORDER BY dia;
