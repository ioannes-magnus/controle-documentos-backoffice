# Projeto de Portfólio — Controle de Documentos e Processos de Backoffice

**Autor:** Walnir João da Silva e Souza · **Ferramentas:** Python, SQL (SQLite), Excel e Power BI (DAX/Power Query)

> **Dados 100% sintéticos**, gerados por script com semente fixa para fins de portfólio.
> Não representam nenhuma empresa, órgão ou operação real, e os responsáveis são códigos
> fictícios (Analista 01–06). O projeto demonstra método, não experiência prévia na função.

## Objetivo e problema

Áreas de backoffice e documentação perdem prazo quando não enxergam a fila: o que entrou,
quem é o responsável, o que vence hoje e onde o retrabalho nasce. Este projeto simula 12 meses
dessa operação e constrói o controle completo: cadastro tratado, indicadores de SLA,
produtividade e qualidade, e uma fila de alertas de vencimento priorizada.

## Dados e tratamento

- Base bruta: 2435 linhas com inconsistências propositais — 35 duplicados,
  responsáveis nulos, status e prioridades com caixa/espaços inconsistentes, datas em formatos
  mistos e 18 conclusões anteriores à entrada.
- Tratamento em Python: deduplicação por ID, padronização de status/prioridade, responsáveis
  nulos marcados como "Não atribuído" (28 casos), datas normalizadas,
  conclusões fora de ordem reabertas como "Em andamento" e cálculo de tempo de atendimento,
  cumprimento de SLA e situação de prazo na referência de 31/12/2025.
- Base tratada: **2400 documentos**, 6 áreas solicitantes, 8 tipos de documento,
  prioridades com SLA de 2 a 15 dias.

## KPIs principais

| Indicador | Valor | Definição |
|---|---|---|
| Documentos no ano | 2400 | Entradas em 2025 |
| Concluídos | 2262 (94.2%) | Status final concluído |
| SLA no prazo | 74.2% | Concluídos até o prazo ÷ concluídos |
| Tempo médio / mediano | 6.4 / 5 dias | Entrada → conclusão |
| Backlog aberto | 76 | Em andamento + pendentes |
| Vencidos / vencem em 3 dias | 29 / 17 | Alertas na referência 31/12/2025 |
| Taxa de retrabalho | 8.9% | Devolvidos para correção |
| Cancelados | 62 | Encerrados sem conclusão |

## Insights

- Engenharia concentra a maior taxa de retrabalho (16.9%), acima da média geral de 8.9% — candidata a checklist de entrada e padronização de modelos.
- Engenharia tem o menor SLA no prazo (56.8%), contra 74.2% no geral.
- Analista 01 acumula o maior backlog (18 documentos abertos) — sinal de sobrecarga e de redistribuição da fila.
- Processo de compra é o tipo mais demorado (tempo médio de 13.4 dias); vale revisar SLA e etapas de aprovação desse fluxo.
- O volume de entradas cresce ao longo do ano e atinge o pico em 2025-12 (254 documentos), exigindo planejamento de capacidade no fim do ano.
- Na referência de 31/12/2025 há 29 documentos vencidos e 17 vencendo em até 3 dias — a fila de alertas prioriza esses casos por prazo e prioridade.

## Como rodar

```bash
pip install pandas openpyxl
python python/gerar_e_tratar_documentos.py
```

O script regenera base bruta/tratada, `dados/resumo_kpis.json`, banco SQLite, consultas e
resultados SQL, planilha Excel, `dashboard.html`, arquivos de Power BI e este README —
sempre com os mesmos números (semente fixa).

## Estrutura

- `dados/` — base bruta, base tratada e resumo de KPIs em JSON
- `python/gerar_e_tratar_documentos.py` — geração, tratamento, KPIs, alertas e exportações
- `sql/` — 8 consultas comentadas (agregações, JOIN, CTE, LAG, RANK), resultados reais e banco SQLite
- `dashboard.html` — dashboard autocontido com KPIs, gráficos, fila de alertas e glossário
- `portfolio_backoffice_documentacao.xlsx` — base, KPIs, alertas, recortes e gráficos nativos
- `powerbi/` — medidas DAX e Power Query (M) prontos para colar, com valores de conferência

## O que o projeto demonstra

Tratamento e qualidade de dados em Python; modelagem e consultas SQL; definição e governança
de indicadores (glossário com definição, fórmula, fonte e responsável); desenho de fila de
alertas por prazo/prioridade; Excel com gráficos; e preparação completa para Power BI.
Conecta com minha experiência em controle documental, padronização de processos e acompanhamento
de indicadores, aplicada aqui a um cenário administrativo simulado.

## Roteiro de apresentação (1 minuto)

"Eu construí um controle de documentos de backoffice com dados sintéticos de 12 meses —
2400 documentos de seis áreas. Em Python eu tratei a base bruta, que tinha
duplicados, nulos e datas inconsistentes, e calculei os indicadores: SLA de 74.2%
no prazo, tempo médio de 6.4 dias e retrabalho de 8.9%.
Em SQL eu analisei produtividade por responsável e retrabalho por área, e montei uma fila de
alertas com os 29 documentos vencidos priorizados. O achado principal foi que
Engenharia concentra o maior retrabalho e Analista 01 o maior backlog — ou seja, o problema
não é só prazo, é distribuição de fila e qualidade na entrada. Tudo está em dashboard, Excel e
pronto para recriar no Power BI com as medidas DAX que deixei no projeto."

## Limitações honestas

Dados sintéticos com padrões plantados (sobrecarga de um analista, área com mais retrabalho,
crescimento de volume no fim do ano); SLAs e tempos são premissas do exercício, não de uma
empresa real. Não há arquivo .pbix: o Power BI entra via DAX e Power Query prontos para colar.
Este projeto não afirma experiência profissional prévia em backoffice/documentação — ele
demonstra as ferramentas e o raciocínio de controle de processos.
