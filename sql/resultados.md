# Resultados das consultas SQL

> Dados 100% sintéticos, gerados por `python/gerar_e_tratar_documentos.py`. Data de referência dos alertas: 31/12/2025.

## 1. Volume e SLA por área solicitante

```sql
SELECT area_solicitante, COUNT(*) AS documentos,
       ROUND(100.0*SUM(CASE WHEN status='Concluído' AND no_prazo=1 THEN 1 ELSE 0 END)
             / SUM(CASE WHEN status='Concluído' THEN 1 ELSE 0 END),1) AS sla_pct
FROM documentos GROUP BY area_solicitante ORDER BY documentos DESC;
```

| area_solicitante | documentos | sla_pct |
|---|---|---|
| Operações | 577 | 77.5 |
| Financeiro | 450 | 86.7 |
| Suprimentos | 383 | 65.2 |
| Engenharia | 366 | 56.8 |
| Comercial | 352 | 70.9 |
| Qualidade | 272 | 86.7 |

## 2. Produtividade e backlog por responsável (JOIN com dimensão)

```sql
SELECT r.responsavel, r.equipe, COUNT(*) AS documentos,
       SUM(CASE WHEN d.status='Concluído' THEN 1 ELSE 0 END) AS concluidos,
       SUM(CASE WHEN d.status IN ('Em andamento','Pendente') THEN 1 ELSE 0 END) AS backlog
FROM documentos d JOIN responsaveis r ON r.responsavel = d.responsavel
GROUP BY r.responsavel, r.equipe ORDER BY concluidos DESC;
```

| responsavel | equipe | documentos | concluidos | backlog |
|---|---|---|---|---|
| Analista 01 | Backoffice | 518 | 489 | 18 |
| Analista 02 | Backoffice | 488 | 459 | 13 |
| Analista 03 | Backoffice | 407 | 383 | 13 |
| Analista 04 | Backoffice | 396 | 371 | 12 |
| Analista 05 | Backoffice | 344 | 325 | 12 |
| Analista 06 | Backoffice | 219 | 210 | 5 |
| Não atribuído | Sem atribuição | 28 | 25 | 3 |

## 3. Tempo médio de atendimento por tipo de documento

```sql
SELECT tipo_documento, COUNT(*) AS concluidos,
       ROUND(AVG(tempo_atendimento_dias),1) AS tempo_medio_dias
FROM documentos WHERE status='Concluído'
GROUP BY tipo_documento ORDER BY tempo_medio_dias DESC;
```

| tipo_documento | concluidos | tempo_medio_dias |
|---|---|---|
| Processo de compra | 118 | 13.4 |
| Contrato | 272 | 11.5 |
| Relatório técnico | 323 | 8.3 |
| Cadastro de fornecedor | 167 | 7.8 |
| Termo de aceite | 198 | 6.2 |
| Certificado | 303 | 5.2 |
| Ordem de serviço | 379 | 4.0 |
| Nota fiscal | 502 | 3.0 |

## 4. Taxa de retrabalho por área (filtro acima da média geral)

```sql
SELECT area_solicitante,
       ROUND(100.0*AVG(CASE WHEN retrabalho='Sim' THEN 1 ELSE 0 END),1) AS retrabalho_pct
FROM documentos GROUP BY area_solicitante
HAVING retrabalho_pct > (SELECT 100.0*AVG(CASE WHEN retrabalho='Sim' THEN 1 ELSE 0 END) FROM documentos)
ORDER BY retrabalho_pct DESC;
```

| area_solicitante | retrabalho_pct |
|---|---|
| Engenharia | 16.9 |
| Suprimentos | 9.7 |
| Comercial | 9.4 |

## 5. Evolução mensal de entradas e variação (window function LAG)

```sql
WITH mensal AS (SELECT mes_entrada, COUNT(*) AS entradas FROM documentos GROUP BY mes_entrada)
SELECT mes_entrada, entradas,
       entradas - LAG(entradas) OVER (ORDER BY mes_entrada) AS variacao_mes_anterior
FROM mensal ORDER BY mes_entrada;
```

| mes_entrada | entradas | variacao_mes_anterior |
|---|---|---|
| 2025-01 | 114 | nan |
| 2025-02 | 138 | 24.0 |
| 2025-03 | 169 | 31.0 |
| 2025-04 | 187 | 18.0 |
| 2025-05 | 192 | 5.0 |
| 2025-06 | 208 | 16.0 |
| 2025-07 | 207 | -1.0 |
| 2025-08 | 218 | 11.0 |
| 2025-09 | 246 | 28.0 |
| 2025-10 | 234 | -12.0 |
| 2025-11 | 233 | -1.0 |
| 2025-12 | 254 | 21.0 |

## 6. Fila de alertas: vencidos e vencendo em até 3 dias (referência 31/12/2025)

```sql
SELECT id_documento, tipo_documento, area_solicitante, responsavel, prioridade,
       prazo_sla, situacao_prazo, dias_para_vencer
FROM documentos WHERE situacao_prazo IN ('Vencido','Vence em até 3 dias')
ORDER BY dias_para_vencer LIMIT 15;
```

| id_documento | tipo_documento | area_solicitante | responsavel | prioridade | prazo_sla | situacao_prazo | dias_para_vencer |
|---|---|---|---|---|---|---|---|
| DOC-01787 | Termo de aceite | Operações | Analista 04 | Baixa | 2025-03-02 | Vencido | -304 |
| DOC-01957 | Certificado | Comercial | Analista 01 | Média | 2025-03-14 | Vencido | -292 |
| DOC-02040 | Nota fiscal | Operações | Analista 04 | Baixa | 2025-03-21 | Vencido | -285 |
| DOC-01731 | Relatório técnico | Comercial | Analista 02 | Média | 2025-04-07 | Vencido | -268 |
| DOC-02315 | Contrato | Suprimentos | Analista 05 | Alta | 2025-04-21 | Vencido | -254 |
| DOC-01189 | Ordem de serviço | Operações | Analista 03 | Crítica | 2025-05-07 | Vencido | -238 |
| DOC-00067 | Relatório técnico | Qualidade | Analista 04 | Crítica | 2025-06-01 | Vencido | -213 |
| DOC-00073 | Certificado | Comercial | Analista 04 | Média | 2025-06-11 | Vencido | -203 |
| DOC-01003 | Contrato | Operações | Analista 02 | Alta | 2025-07-14 | Vencido | -170 |
| DOC-01227 | Nota fiscal | Engenharia | Analista 03 | Média | 2025-07-22 | Vencido | -162 |
| DOC-00529 | Ordem de serviço | Operações | Analista 01 | Baixa | 2025-07-30 | Vencido | -154 |
| DOC-02002 | Contrato | Engenharia | Analista 05 | Média | 2025-08-09 | Vencido | -144 |
| DOC-00778 | Termo de aceite | Suprimentos | Analista 02 | Média | 2025-08-15 | Vencido | -138 |
| DOC-02109 | Nota fiscal | Comercial | Analista 01 | Média | 2025-09-04 | Vencido | -118 |
| DOC-01394 | Ordem de serviço | Qualidade | Analista 02 | Crítica | 2025-09-26 | Vencido | -96 |

## 7. Ranking de responsáveis por SLA (window function RANK)

```sql
WITH sla AS (
  SELECT responsavel,
    ROUND(100.0*AVG(no_prazo),1) AS sla_pct, COUNT(*) AS concluidos
  FROM documentos WHERE status='Concluído' AND responsavel <> 'Não atribuído'
  GROUP BY responsavel)
SELECT responsavel, concluidos, sla_pct,
       RANK() OVER (ORDER BY sla_pct DESC) AS posicao
FROM sla ORDER BY posicao;
```

| responsavel | concluidos | sla_pct | posicao |
|---|---|---|---|
| Analista 03 | 383 | 81.5 | 1 |
| Analista 05 | 325 | 76.3 | 2 |
| Analista 06 | 210 | 75.2 | 3 |
| Analista 02 | 459 | 74.7 | 4 |
| Analista 04 | 371 | 73.3 | 5 |
| Analista 01 | 489 | 67.7 | 6 |

## 8. SLA por prioridade (CTE)

```sql
WITH base AS (SELECT * FROM documentos WHERE status='Concluído')
SELECT prioridade, COUNT(*) AS concluidos,
       ROUND(100.0*AVG(no_prazo),1) AS sla_pct,
       ROUND(AVG(tempo_atendimento_dias),1) AS tempo_medio_dias
FROM base GROUP BY prioridade
ORDER BY CASE prioridade WHEN 'Crítica' THEN 1 WHEN 'Alta' THEN 2 WHEN 'Média' THEN 3 ELSE 4 END;
```

| prioridade | concluidos | sla_pct | tempo_medio_dias |
|---|---|---|---|
| Crítica | 196 | 30.1 | 5.7 |
| Alta | 566 | 61.0 | 5.4 |
| Média | 1031 | 82.3 | 6.8 |
| Baixa | 469 | 90.6 | 7.2 |
