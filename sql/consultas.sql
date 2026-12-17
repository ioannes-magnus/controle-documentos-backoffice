-- Projeto de portfólio: Controle de Documentos e Processos de Backoffice
-- DADOS 100% SINTÉTICOS. Banco: documentos.db (fato documentos + dimensões areas/responsaveis)

-- 1. Volume e SLA por área solicitante
SELECT area_solicitante, COUNT(*) AS documentos,
       ROUND(100.0*SUM(CASE WHEN status='Concluído' AND no_prazo=1 THEN 1 ELSE 0 END)
             / SUM(CASE WHEN status='Concluído' THEN 1 ELSE 0 END),1) AS sla_pct
FROM documentos GROUP BY area_solicitante ORDER BY documentos DESC;

-- 2. Produtividade e backlog por responsável (JOIN com dimensão)
SELECT r.responsavel, r.equipe, COUNT(*) AS documentos,
       SUM(CASE WHEN d.status='Concluído' THEN 1 ELSE 0 END) AS concluidos,
       SUM(CASE WHEN d.status IN ('Em andamento','Pendente') THEN 1 ELSE 0 END) AS backlog
FROM documentos d JOIN responsaveis r ON r.responsavel = d.responsavel
GROUP BY r.responsavel, r.equipe ORDER BY concluidos DESC;

-- 3. Tempo médio de atendimento por tipo de documento
SELECT tipo_documento, COUNT(*) AS concluidos,
       ROUND(AVG(tempo_atendimento_dias),1) AS tempo_medio_dias
FROM documentos WHERE status='Concluído'
GROUP BY tipo_documento ORDER BY tempo_medio_dias DESC;

-- 4. Taxa de retrabalho por área (filtro acima da média geral)
SELECT area_solicitante,
       ROUND(100.0*AVG(CASE WHEN retrabalho='Sim' THEN 1 ELSE 0 END),1) AS retrabalho_pct
FROM documentos GROUP BY area_solicitante
HAVING retrabalho_pct > (SELECT 100.0*AVG(CASE WHEN retrabalho='Sim' THEN 1 ELSE 0 END) FROM documentos)
ORDER BY retrabalho_pct DESC;

-- 5. Evolução mensal de entradas e variação (window function LAG)
WITH mensal AS (SELECT mes_entrada, COUNT(*) AS entradas FROM documentos GROUP BY mes_entrada)
SELECT mes_entrada, entradas,
       entradas - LAG(entradas) OVER (ORDER BY mes_entrada) AS variacao_mes_anterior
FROM mensal ORDER BY mes_entrada;

-- 6. Fila de alertas: vencidos e vencendo em até 3 dias (referência 31/12/2025)
SELECT id_documento, tipo_documento, area_solicitante, responsavel, prioridade,
       prazo_sla, situacao_prazo, dias_para_vencer
FROM documentos WHERE situacao_prazo IN ('Vencido','Vence em até 3 dias')
ORDER BY dias_para_vencer LIMIT 15;

-- 7. Ranking de responsáveis por SLA (window function RANK)
WITH sla AS (
  SELECT responsavel,
    ROUND(100.0*AVG(no_prazo),1) AS sla_pct, COUNT(*) AS concluidos
  FROM documentos WHERE status='Concluído' AND responsavel <> 'Não atribuído'
  GROUP BY responsavel)
SELECT responsavel, concluidos, sla_pct,
       RANK() OVER (ORDER BY sla_pct DESC) AS posicao
FROM sla ORDER BY posicao;

-- 8. SLA por prioridade (CTE)
WITH base AS (SELECT * FROM documentos WHERE status='Concluído')
SELECT prioridade, COUNT(*) AS concluidos,
       ROUND(100.0*AVG(no_prazo),1) AS sla_pct,
       ROUND(AVG(tempo_atendimento_dias),1) AS tempo_medio_dias
FROM base GROUP BY prioridade
ORDER BY CASE prioridade WHEN 'Crítica' THEN 1 WHEN 'Alta' THEN 2 WHEN 'Média' THEN 3 ELSE 4 END;

