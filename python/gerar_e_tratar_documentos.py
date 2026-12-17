#!/usr/bin/env python3
"""
Projeto de portfólio — Controle de Documentos e Processos de Backoffice.
Autor do portfólio: Walnir João da Silva e Souza.

DADOS 100% SINTÉTICOS: gerados por este script com semente fixa.
Não representam nenhuma empresa, órgão ou operação real.

O script gera a base bruta (com inconsistências propositais), trata os dados,
calcula KPIs de SLA/produtividade/qualidade, gera alertas de vencimento e
exporta CSV, SQLite, Excel, dashboard HTML, consultas SQL com resultados,
medidas DAX/Power Query e o README com números conferidos.
"""
import json
import random
import sqlite3
from datetime import date, timedelta
from pathlib import Path

import pandas as pd

SEMENTE = 20261216
REF = date(2025, 12, 31)  # data de referência p/ backlog e alertas
RAIZ = Path(__file__).resolve().parent.parent
rng = random.Random(SEMENTE)

TIPOS = {  # tipo: (peso, tempo médio de atendimento em dias)
    "Contrato": (0.14, 11.0),
    "Nota fiscal": (0.22, 3.0),
    "Certificado": (0.13, 5.0),
    "Relatório técnico": (0.15, 8.0),
    "Ordem de serviço": (0.16, 4.0),
    "Termo de aceite": (0.08, 6.0),
    "Cadastro de fornecedor": (0.07, 7.0),
    "Processo de compra": (0.05, 13.0),
}
AREAS = {  # área: (peso, fator de retrabalho, fator de atraso)
    "Operações": (0.24, 1.0, 1.0),
    "Financeiro": (0.20, 0.7, 0.8),
    "Suprimentos": (0.16, 1.2, 1.25),
    "Qualidade": (0.12, 0.6, 0.7),
    "Comercial": (0.14, 1.1, 1.05),
    "Engenharia": (0.14, 1.7, 1.45),
}
RESPONSAVEIS = [f"Analista {i:02d}" for i in range(1, 7)]
PESOS_RESP = [0.22, 0.20, 0.18, 0.16, 0.14, 0.10]  # Analista 01 mais sobrecarregado
PRIORIDADES = {"Crítica": (0.08, 2), "Alta": (0.27, 5), "Média": (0.45, 10), "Baixa": (0.20, 15)}  # peso, SLA dias


def escolher(d):
    return rng.choices(list(d), weights=[v[0] for v in d.values()])[0]


def gerar_bruta(n=2400):
    linhas = []
    inicio = date(2025, 1, 1)
    for i in range(1, n + 1):
        # volume cresce ao longo do ano, com pico em novembro/dezembro
        dia = int(rng.betavariate(1.25, 1.0) * 364)
        entrada = inicio + timedelta(days=min(dia, 364))
        tipo, area = escolher(TIPOS), escolher(AREAS)
        prioridade = escolher(PRIORIDADES)
        sla = PRIORIDADES[prioridade][1]
        prazo = entrada + timedelta(days=sla)
        responsavel = rng.choices(RESPONSAVEIS, weights=PESOS_RESP)[0]
        _, fator_retrab, fator_atraso = AREAS[area]
        # tempo de atendimento: média do tipo, ajustada por área/prioridade/responsável
        media = TIPOS[tipo][1] * fator_atraso
        if prioridade in ("Crítica", "Alta"):
            media *= 0.75
        if responsavel == "Analista 01":
            media *= 1.35  # sobrecarga plantada
        tempo = max(0, round(rng.gauss(media, media * 0.45)))
        conclusao = entrada + timedelta(days=tempo)
        retrabalho = rng.random() < 0.09 * fator_retrab
        if conclusao > REF:
            status = rng.choices(["Em andamento", "Pendente"], weights=[0.65, 0.35])[0]
            conclusao_txt = ""
        elif rng.random() < 0.02:
            status, conclusao_txt = "Cancelado", conclusao.isoformat()
        else:
            status, conclusao_txt = "Concluído", conclusao.isoformat()
        linhas.append({
            "id_documento": f"DOC-{i:05d}", "data_entrada": entrada.isoformat(),
            "tipo_documento": tipo, "area_solicitante": area,
            "responsavel": responsavel, "prioridade": prioridade,
            "prazo_sla": prazo.isoformat(), "data_conclusao": conclusao_txt,
            "status": status, "retrabalho": "Sim" if retrabalho else "Não",
        })
    df = pd.DataFrame(linhas)
    # --- inconsistências propositais (documentadas no README) ---
    df = pd.concat([df, df.sample(35, random_state=1)], ignore_index=True)  # duplicados
    idx = df.sample(28, random_state=2).index
    df.loc[idx, "responsavel"] = ""                                          # nulos
    idx = df.sample(60, random_state=3).index
    df.loc[idx, "status"] = df.loc[idx, "status"].map(
        lambda s: rng.choice([s.upper(), s.lower() + " ", s.replace("í", "i")]))
    idx = df.sample(45, random_state=4).index
    df.loc[idx, "data_entrada"] = pd.to_datetime(df.loc[idx, "data_entrada"]).dt.strftime("%d/%m/%Y")
    concl = df[df["data_conclusao"] != ""].sample(18, random_state=5).index
    df.loc[concl, "data_conclusao"] = (
        pd.to_datetime(df.loc[concl, "data_entrada"], dayfirst=True, format="mixed")
        - pd.Timedelta(days=3)).dt.strftime("%Y-%m-%d")                      # conclusão antes da entrada
    idx = df.sample(30, random_state=6).index
    df.loc[idx, "prioridade"] = df.loc[idx, "prioridade"].str.upper()
    return df.sample(frac=1, random_state=7).reset_index(drop=True)


def tratar(df_bruta):
    df = df_bruta.copy()
    antes = len(df)
    df = df.drop_duplicates(subset="id_documento", keep="first")
    dup = antes - len(df)
    df["status"] = (df["status"].str.strip().str.lower()
                    .replace({"concluido": "concluído", "em andamento": "em andamento"})
                    .str.capitalize())
    df["prioridade"] = df["prioridade"].str.strip().str.capitalize()
    df["responsavel"] = df["responsavel"].replace("", "Não atribuído").fillna("Não atribuído")
    for c in ["data_entrada", "prazo_sla", "data_conclusao"]:
        df[c] = pd.to_datetime(df[c], dayfirst=True, format="mixed", errors="coerce")
    fora_ordem = int((df["data_conclusao"] < df["data_entrada"]).sum())
    df.loc[df["data_conclusao"] < df["data_entrada"], ["data_conclusao", "status"]] = [pd.NaT, "Em andamento"]
    df["tempo_atendimento_dias"] = (df["data_conclusao"] - df["data_entrada"]).dt.days
    df["no_prazo"] = (df["data_conclusao"] <= df["prazo_sla"]).astype("boolean")
    df.loc[df["data_conclusao"].isna(), "no_prazo"] = pd.NA
    df["dias_atraso"] = (df["data_conclusao"] - df["prazo_sla"]).dt.days.clip(lower=0)
    aberto = df["status"].isin(["Em andamento", "Pendente"])
    ref = pd.Timestamp(REF)
    df["situacao_prazo"] = "Concluído/cancelado"
    df.loc[aberto & (df["prazo_sla"] < ref), "situacao_prazo"] = "Vencido"
    df.loc[aberto & (df["prazo_sla"] >= ref) & (df["prazo_sla"] <= ref + pd.Timedelta(days=3)),
           "situacao_prazo"] = "Vence em até 3 dias"
    df.loc[aberto & (df["prazo_sla"] > ref + pd.Timedelta(days=3)), "situacao_prazo"] = "Dentro do prazo"
    df["dias_para_vencer"] = (df["prazo_sla"] - ref).dt.days
    df["mes_entrada"] = df["data_entrada"].dt.strftime("%Y-%m")
    return df.sort_values("id_documento").reset_index(drop=True), dup, fora_ordem


def kpis(df):
    concl = df[df["status"] == "Concluído"]
    abertos = df[df["status"].isin(["Em andamento", "Pendente"])]
    k = {
        "total_documentos": int(len(df)),
        "concluidos": int(len(concl)),
        "pct_concluidos": round(len(concl) / len(df) * 100, 1),
        "sla_no_prazo_pct": round(concl["no_prazo"].mean() * 100, 1),
        "tempo_medio_dias": round(concl["tempo_atendimento_dias"].mean(), 1),
        "tempo_mediano_dias": float(concl["tempo_atendimento_dias"].median()),
        "backlog_abertos": int(len(abertos)),
        "vencidos": int((df["situacao_prazo"] == "Vencido").sum()),
        "vencem_3_dias": int((df["situacao_prazo"] == "Vence em até 3 dias").sum()),
        "taxa_retrabalho_pct": round((df["retrabalho"] == "Sim").mean() * 100, 1),
        "cancelados": int((df["status"] == "Cancelado").sum()),
        "nao_atribuidos": int((df["responsavel"] == "Não atribuído").sum()),
    }
    por_area = df.groupby("area_solicitante").apply(lambda g: pd.Series({
        "documentos": len(g),
        "sla_pct": round(g[g.status == "Concluído"]["no_prazo"].mean() * 100, 1),
        "retrabalho_pct": round((g["retrabalho"] == "Sim").mean() * 100, 1),
        "backlog": int(g["status"].isin(["Em andamento", "Pendente"]).sum()),
    })).sort_values("documentos", ascending=False)
    por_resp = df[df.responsavel != "Não atribuído"].groupby("responsavel").apply(lambda g: pd.Series({
        "documentos": len(g), "concluidos": int((g.status == "Concluído").sum()),
        "sla_pct": round(g[g.status == "Concluído"]["no_prazo"].mean() * 100, 1),
        "tempo_medio": round(g[g.status == "Concluído"]["tempo_atendimento_dias"].mean(), 1),
        "backlog": int(g["status"].isin(["Em andamento", "Pendente"]).sum()),
    })).sort_values("concluidos", ascending=False)
    por_mes = df.groupby("mes_entrada").apply(lambda g: pd.Series({
        "entradas": len(g),
        "sla_pct": round(g[g.status == "Concluído"]["no_prazo"].mean() * 100, 1),
        "retrabalho_pct": round((g["retrabalho"] == "Sim").mean() * 100, 1),
    }))
    por_tipo = df.groupby("tipo_documento").apply(lambda g: pd.Series({
        "documentos": len(g),
        "tempo_medio": round(g[g.status == "Concluído"]["tempo_atendimento_dias"].mean(), 1),
        "sla_pct": round(g[g.status == "Concluído"]["no_prazo"].mean() * 100, 1),
    })).sort_values("documentos", ascending=False)
    alertas = (df[df.situacao_prazo.isin(["Vencido", "Vence em até 3 dias"])]
               .sort_values(["dias_para_vencer", "prioridade"])
               [["id_documento", "tipo_documento", "area_solicitante", "responsavel",
                 "prioridade", "prazo_sla", "status", "situacao_prazo", "dias_para_vencer"]])
    return k, por_area, por_resp, por_mes, por_tipo, alertas


CONSULTAS = [
    ("1. Volume e SLA por área solicitante",
     """SELECT area_solicitante, COUNT(*) AS documentos,
       ROUND(100.0*SUM(CASE WHEN status='Concluído' AND no_prazo=1 THEN 1 ELSE 0 END)
             / SUM(CASE WHEN status='Concluído' THEN 1 ELSE 0 END),1) AS sla_pct
FROM documentos GROUP BY area_solicitante ORDER BY documentos DESC;"""),
    ("2. Produtividade e backlog por responsável (JOIN com dimensão)",
     """SELECT r.responsavel, r.equipe, COUNT(*) AS documentos,
       SUM(CASE WHEN d.status='Concluído' THEN 1 ELSE 0 END) AS concluidos,
       SUM(CASE WHEN d.status IN ('Em andamento','Pendente') THEN 1 ELSE 0 END) AS backlog
FROM documentos d JOIN responsaveis r ON r.responsavel = d.responsavel
GROUP BY r.responsavel, r.equipe ORDER BY concluidos DESC;"""),
    ("3. Tempo médio de atendimento por tipo de documento",
     """SELECT tipo_documento, COUNT(*) AS concluidos,
       ROUND(AVG(tempo_atendimento_dias),1) AS tempo_medio_dias
FROM documentos WHERE status='Concluído'
GROUP BY tipo_documento ORDER BY tempo_medio_dias DESC;"""),
    ("4. Taxa de retrabalho por área (filtro acima da média geral)",
     """SELECT area_solicitante,
       ROUND(100.0*AVG(CASE WHEN retrabalho='Sim' THEN 1 ELSE 0 END),1) AS retrabalho_pct
FROM documentos GROUP BY area_solicitante
HAVING retrabalho_pct > (SELECT 100.0*AVG(CASE WHEN retrabalho='Sim' THEN 1 ELSE 0 END) FROM documentos)
ORDER BY retrabalho_pct DESC;"""),
    ("5. Evolução mensal de entradas e variação (window function LAG)",
     """WITH mensal AS (SELECT mes_entrada, COUNT(*) AS entradas FROM documentos GROUP BY mes_entrada)
SELECT mes_entrada, entradas,
       entradas - LAG(entradas) OVER (ORDER BY mes_entrada) AS variacao_mes_anterior
FROM mensal ORDER BY mes_entrada;"""),
    ("6. Fila de alertas: vencidos e vencendo em até 3 dias (referência 31/12/2025)",
     """SELECT id_documento, tipo_documento, area_solicitante, responsavel, prioridade,
       prazo_sla, situacao_prazo, dias_para_vencer
FROM documentos WHERE situacao_prazo IN ('Vencido','Vence em até 3 dias')
ORDER BY dias_para_vencer LIMIT 15;"""),
    ("7. Ranking de responsáveis por SLA (window function RANK)",
     """WITH sla AS (
  SELECT responsavel,
    ROUND(100.0*AVG(no_prazo),1) AS sla_pct, COUNT(*) AS concluidos
  FROM documentos WHERE status='Concluído' AND responsavel <> 'Não atribuído'
  GROUP BY responsavel)
SELECT responsavel, concluidos, sla_pct,
       RANK() OVER (ORDER BY sla_pct DESC) AS posicao
FROM sla ORDER BY posicao;"""),
    ("8. SLA por prioridade (CTE)",
     """WITH base AS (SELECT * FROM documentos WHERE status='Concluído')
SELECT prioridade, COUNT(*) AS concluidos,
       ROUND(100.0*AVG(no_prazo),1) AS sla_pct,
       ROUND(AVG(tempo_atendimento_dias),1) AS tempo_medio_dias
FROM base GROUP BY prioridade
ORDER BY CASE prioridade WHEN 'Crítica' THEN 1 WHEN 'Alta' THEN 2 WHEN 'Média' THEN 3 ELSE 4 END;"""),
]


def exportar_sql(df):
    db = RAIZ / "sql" / "documentos.db"
    db.unlink(missing_ok=True)
    con = sqlite3.connect(db)
    fato = df.copy()
    for c in ["data_entrada", "prazo_sla", "data_conclusao"]:
        fato[c] = fato[c].dt.strftime("%Y-%m-%d")
    fato["no_prazo"] = fato["no_prazo"].astype("Int64")
    fato.to_sql("documentos", con, index=False)
    pd.DataFrame({"area_solicitante": list(AREAS),
                  "descricao": [f"Área solicitante {a} (sintética)" for a in AREAS]}
                 ).to_sql("areas", con, index=False)
    pd.DataFrame({"responsavel": RESPONSAVEIS + ["Não atribuído"],
                  "equipe": ["Backoffice"] * 6 + ["Sem atribuição"]}
                 ).to_sql("responsaveis", con, index=False)
    sql_txt = ("-- Projeto de portfólio: Controle de Documentos e Processos de Backoffice\n"
               "-- DADOS 100% SINTÉTICOS. Banco: documentos.db (fato documentos + dimensões areas/responsaveis)\n\n")
    md = ["# Resultados das consultas SQL\n",
          "> Dados 100% sintéticos, gerados por `python/gerar_e_tratar_documentos.py`. "
          "Data de referência dos alertas: 31/12/2025.\n"]
    for titulo, q in CONSULTAS:
        sql_txt += f"-- {titulo}\n{q}\n\n"
        res = pd.read_sql(q, con)
        md.append(f"## {titulo}\n\n```sql\n{q}\n```\n")
        cab = "| " + " | ".join(res.columns) + " |"
        sep = "|" + "---|" * len(res.columns)
        linhas = ["| " + " | ".join(str(v) for v in r) + " |" for r in res.itertuples(index=False)]
        md.append("\n".join([cab, sep] + linhas) + "\n")
    con.close()
    (RAIZ / "sql" / "consultas.sql").write_text(sql_txt, encoding="utf-8")
    (RAIZ / "sql" / "resultados.md").write_text("\n".join(md), encoding="utf-8")


def exportar_excel(df, k, por_area, por_resp, por_mes, alertas):
    from openpyxl.chart import BarChart, LineChart, Reference
    from openpyxl.styles import Font, PatternFill
    caminho = RAIZ / "portfolio_backoffice_documentacao.xlsx"
    base = df.copy()
    for c in ["data_entrada", "prazo_sla", "data_conclusao"]:
        base[c] = base[c].dt.date
    with pd.ExcelWriter(caminho, engine="openpyxl") as xl:
        base.to_excel(xl, sheet_name="Base tratada", index=False)
        pd.DataFrame([{"Indicador": a, "Valor": b} for a, b in k.items()]
                     ).to_excel(xl, sheet_name="KPIs", index=False)
        al = alertas.copy(); al["prazo_sla"] = al["prazo_sla"].dt.date
        al.to_excel(xl, sheet_name="Alertas e pendências", index=False)
        por_area.to_excel(xl, sheet_name="Por área")
        por_resp.to_excel(xl, sheet_name="Por responsável")
        por_mes.to_excel(xl, sheet_name="Por mês")
        wb = xl.book
        cab = PatternFill("solid", fgColor="1F4E79")
        for ws in wb.worksheets:
            for cel in ws[1]:
                cel.font = Font(bold=True, color="FFFFFF"); cel.fill = cab
            ws.freeze_panes = "A2"
            for col in ws.columns:
                ws.column_dimensions[col[0].column_letter].width = min(
                    34, max(12, max(len(str(c.value or "")) for c in col) + 2))
        ws = wb["Por área"]
        ch = BarChart(); ch.title = "Documentos e backlog por área"
        ch.add_data(Reference(ws, min_col=2, min_row=1, max_row=ws.max_row), titles_from_data=True)
        ch.add_data(Reference(ws, min_col=5, min_row=1, max_row=ws.max_row), titles_from_data=True)
        ch.set_categories(Reference(ws, min_col=1, min_row=2, max_row=ws.max_row))
        ws.add_chart(ch, "G2")
        ws = wb["Por mês"]
        ch = LineChart(); ch.title = "Entradas por mês"
        ch.add_data(Reference(ws, min_col=2, min_row=1, max_row=ws.max_row), titles_from_data=True)
        ch.set_categories(Reference(ws, min_col=1, min_row=2, max_row=ws.max_row))
        ws.add_chart(ch, "F2")
        ws = wb["Por responsável"]
        ch = BarChart(); ch.title = "Concluídos e backlog por responsável"
        ch.add_data(Reference(ws, min_col=3, min_row=1, max_row=ws.max_row), titles_from_data=True)
        ch.add_data(Reference(ws, min_col=6, min_row=1, max_row=ws.max_row), titles_from_data=True)
        ch.set_categories(Reference(ws, min_col=1, min_row=2, max_row=ws.max_row))
        ws.add_chart(ch, "H2")
    return caminho


def barras(serie, sufixo=""):
    mx = serie.max()
    return "".join(
        f'<div class="linha"><span>{i}</span><div class="trilho">'
        f'<div class="barra" style="width:{v/mx*100:.0f}%"></div></div><b>{v}{sufixo}</b></div>'
        for i, v in serie.items())


def exportar_dashboard(k, por_area, por_resp, por_mes, por_tipo, alertas, insights):
    meses = por_mes["entradas"]
    mx = meses.max()
    pontos = " ".join(f"{i*(560/(len(meses)-1)):.0f},{150-v/mx*130:.0f}" for i, v in enumerate(meses))
    rotulos = "".join(f'<text x="{i*(560/(len(meses)-1)):.0f}" y="168" font-size="9" '
                      f'text-anchor="middle" fill="#5b6b7a">{m[5:]}</text>'
                      for i, m in enumerate(meses.index))
    linhas_alerta = "".join(
        f"<tr><td>{r.id_documento}</td><td>{r.tipo_documento}</td><td>{r.area_solicitante}</td>"
        f"<td>{r.responsavel}</td><td>{r.prioridade}</td><td>{r.prazo_sla:%d/%m/%Y}</td>"
        f'<td class="{"vencido" if r.situacao_prazo=="Vencido" else "urgente"}">{r.situacao_prazo}</td></tr>'
        for r in alertas.head(12).itertuples())
    cards = "".join(f'<div class="card"><small>{t}</small><strong>{v}</strong></div>' for t, v in [
        ("Documentos no ano", f"{k['total_documentos']:,}".replace(",", ".")),
        ("Concluídos", f"{k['pct_concluidos']}%"),
        ("SLA no prazo", f"{k['sla_no_prazo_pct']}%"),
        ("Tempo médio", f"{k['tempo_medio_dias']} dias"),
        ("Backlog aberto", k["backlog_abertos"]),
        ("Vencidos", k["vencidos"]),
        ("Vencem em 3 dias", k["vencem_3_dias"]),
        ("Retrabalho", f"{k['taxa_retrabalho_pct']}%"),
    ])
    glossario = "".join(f"<tr><td>{a}</td><td>{b}</td><td>{c}</td><td>{d}</td><td>{e}</td></tr>" for a, b, c, d, e in [
        ("SLA no prazo", "% de concluídos até o prazo", "concluídos no prazo ÷ concluídos", "Base de documentos", "Backoffice"),
        ("Tempo médio de atendimento", "Dias entre entrada e conclusão", "média(data_conclusão − data_entrada)", "Base de documentos", "Backoffice"),
        ("Backlog", "Documentos em andamento ou pendentes", "contagem de abertos na referência", "Base de documentos", "Coordenação"),
        ("Vencidos", "Abertos com prazo anterior à referência", "contagem(prazo &lt; 31/12/2025)", "Base de documentos", "Responsável"),
        ("Taxa de retrabalho", "% devolvidos para correção", "retrabalho = Sim ÷ total", "Base de documentos", "Qualidade"),
        ("Produtividade", "Concluídos por responsável no período", "contagem de concluídos por analista", "Base de documentos", "Coordenação"),
    ])
    html = """<!DOCTYPE html><html lang="pt-BR"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Backoffice e Documentação — Dashboard de Portfólio</title><style>
*{box-sizing:border-box}body{font-family:Segoe UI,Arial,sans-serif;margin:0;background:#eef2f6;color:#17324a}
header{background:#1f4e79;color:#fff;padding:28px 5vw}h1{margin:0 0 6px;font-size:26px}
main{padding:20px 5vw 40px}.nota{background:#fff3cd;border:1px solid #e3c86b;padding:10px 14px;border-radius:8px}
.cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:12px;margin:18px 0}
.card{background:#fff;border-radius:10px;padding:14px;box-shadow:0 1px 4px #0002}
.card small{color:#5b6b7a;display:block}.card strong{font-size:24px}
.grade{display:grid;grid-template-columns:repeat(auto-fit,minmax(320px,1fr));gap:14px}
section{background:#fff;border-radius:10px;padding:16px;box-shadow:0 1px 4px #0002;margin-bottom:14px}
.linha{display:grid;grid-template-columns:130px 1fr 52px;gap:8px;align-items:center;margin:7px 0;font-size:13px}
.trilho{background:#dbe6f0;border-radius:5px;height:14px}.barra{background:#2e75b6;height:14px;border-radius:5px}
table{width:100%;border-collapse:collapse;font-size:13px}th,td{padding:7px;border-bottom:1px solid #dde5ec;text-align:left}
.vencido{color:#b42318;font-weight:700}.urgente{color:#b54708;font-weight:700}
footer{color:#5b6b7a;font-size:12px;padding:0 5vw 26px}</style></head><body>
<header><h1>Controle de Documentos e Processos de Backoffice</h1>
<div>Projeto de portfólio de Walnir João da Silva e Souza · Python · SQL · Excel · Power BI</div></header>
<main><p class="nota"><b>Dados 100% sintéticos</b>, gerados por script para fins de portfólio.
Não representam nenhuma empresa ou operação real. Referência dos alertas: 31/12/2025.</p>
<div class="cards">__CARDS__</div>
<div class="grade">
<section><h2>Documentos por área solicitante</h2>__AREA__</section>
<section><h2>SLA no prazo por área (%)</h2>__SLA_AREA__</section>
<section><h2>Concluídos por responsável</h2>__RESP__</section>
<section><h2>Tempo médio por tipo de documento (dias)</h2>__TIPO__</section>
</div>
<section><h2>Entradas por mês</h2>
<svg viewBox="0 0 580 180" width="100%"><polyline fill="none" stroke="#2e75b6" stroke-width="3"
points="__PONTOS__"/>__ROTULOS__</svg></section>
<section><h2>Fila de alertas de vencimento (12 mais urgentes)</h2>
<table><tr><th>ID</th><th>Tipo</th><th>Área</th><th>Responsável</th><th>Prioridade</th><th>Prazo</th><th>Situação</th></tr>
__ALERTAS__</table></section>
<section><h2>Insights</h2><ul>__INSIGHTS__</ul></section>
<section><h2>Glossário de indicadores</h2>
<table><tr><th>Indicador</th><th>Definição</th><th>Fórmula</th><th>Fonte</th><th>Responsável</th></tr>
__GLOSSARIO__</table></section></main>
<footer>Gerado por python/gerar_e_tratar_documentos.py · base tratada em dados/documentos_processos.csv</footer>
</body></html>"""
    html = (html.replace("__CARDS__", cards)
            .replace("__AREA__", barras(por_area["documentos"]))
            .replace("__SLA_AREA__", barras(por_area["sla_pct"], "%"))
            .replace("__RESP__", barras(por_resp["concluidos"]))
            .replace("__TIPO__", barras(por_tipo["tempo_medio"]))
            .replace("__PONTOS__", pontos).replace("__ROTULOS__", rotulos)
            .replace("__ALERTAS__", linhas_alerta)
            .replace("__INSIGHTS__", "".join(f"<li>{i}</li>" for i in insights))
            .replace("__GLOSSARIO__", glossario))
    (RAIZ / "dashboard.html").write_text(html, encoding="utf-8")


def exportar_powerbi(k):
    dax = f"""MEDIDAS DAX — Controle de Documentos e Backoffice (dados sintéticos)
Como usar: importe dados/documentos_processos.csv no Power BI Desktop como tabela "documentos",
crie as medidas abaixo em Modelagem > Nova medida e monte os visuais.
Valores de conferência esperados: total {k['total_documentos']}, SLA {k['sla_no_prazo_pct']}%, backlog {k['backlog_abertos']}, vencidos {k['vencidos']}.

Total de Documentos = COUNTROWS(documentos)
Concluídos = CALCULATE([Total de Documentos], documentos[status] = "Concluído")
% Concluídos = DIVIDE([Concluídos], [Total de Documentos])
Concluídos no Prazo = CALCULATE([Concluídos], documentos[no_prazo] = TRUE())
SLA no Prazo % = DIVIDE([Concluídos no Prazo], [Concluídos])
Tempo Médio de Atendimento = AVERAGE(documentos[tempo_atendimento_dias])
Backlog = CALCULATE([Total de Documentos], documentos[status] IN {{"Em andamento", "Pendente"}})
Vencidos = CALCULATE([Total de Documentos], documentos[situacao_prazo] = "Vencido")
Vencem em 3 Dias = CALCULATE([Total de Documentos], documentos[situacao_prazo] = "Vence em até 3 dias")
Taxa de Retrabalho % = DIVIDE(CALCULATE([Total de Documentos], documentos[retrabalho] = "Sim"), [Total de Documentos])
Não Atribuídos = CALCULATE([Total de Documentos], documentos[responsavel] = "Não atribuído")
"""
    m = """// POWER QUERY (M) — importação e padronização (dados sintéticos)
// Como usar: Página Inicial > Transformar dados > Nova fonte > Arquivo CSV,
// selecione dados/documentos_processos.csv e confira os tipos abaixo no Editor Avançado.
let
    Fonte = Csv.Document(File.Contents("documentos_processos.csv"),
        [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.None]),
    Cabecalhos = Table.PromoteHeaders(Fonte, [PromoteAllScalars=true]),
    Tipos = Table.TransformColumnTypes(Cabecalhos, {
        {"data_entrada", type date}, {"prazo_sla", type date},
        {"data_conclusao", type date}, {"tempo_atendimento_dias", Int64.Type},
        {"dias_para_vencer", Int64.Type}}),
    TextoLimpo = Table.TransformColumns(Tipos, {
        {"status", Text.Trim, type text}, {"prioridade", Text.Trim, type text}}),
    SemDuplicados = Table.Distinct(TextoLimpo, {"id_documento"})
in
    SemDuplicados
"""
    (RAIZ / "powerbi" / "medidas_dax.txt").write_text(dax, encoding="utf-8")
    (RAIZ / "powerbi" / "power_query_m.txt").write_text(m, encoding="utf-8")


def main():
    bruta = gerar_bruta()
    df, dup, fora_ordem = tratar(bruta)
    k, por_area, por_resp, por_mes, por_tipo, alertas = kpis(df)
    (RAIZ / "dados").mkdir(exist_ok=True)
    bruta.to_csv(RAIZ / "dados" / "documentos_processos_bruta.csv", index=False)
    saida = df.copy()
    for c in ["data_entrada", "prazo_sla", "data_conclusao"]:
        saida[c] = saida[c].dt.strftime("%Y-%m-%d")
    saida.to_csv(RAIZ / "dados" / "documentos_processos.csv", index=False)
    (RAIZ / "dados" / "resumo_kpis.json").write_text(
        json.dumps(k, ensure_ascii=False, indent=2), encoding="utf-8")
    exportar_sql(df)
    exportar_excel(df, k, por_area, por_resp, por_mes, alertas)
    area_retrab = por_area["retrabalho_pct"].idxmax()
    area_sla = por_area["sla_pct"].idxmin()
    resp_backlog = por_resp["backlog"].idxmax()
    tipo_lento = por_tipo["tempo_medio"].idxmax()
    mes_pico = por_mes["entradas"].idxmax()
    insights = [
        f"{area_retrab} concentra a maior taxa de retrabalho ({por_area.loc[area_retrab,'retrabalho_pct']}%), "
        f"acima da média geral de {k['taxa_retrabalho_pct']}% — candidata a checklist de entrada e padronização de modelos.",
        f"{area_sla} tem o menor SLA no prazo ({por_area.loc[area_sla,'sla_pct']}%), contra {k['sla_no_prazo_pct']}% no geral.",
        f"{resp_backlog} acumula o maior backlog ({int(por_resp.loc[resp_backlog,'backlog'])} documentos abertos) — sinal de sobrecarga e de redistribuição da fila.",
        f"{tipo_lento} é o tipo mais demorado (tempo médio de {por_tipo.loc[tipo_lento,'tempo_medio']} dias); vale revisar SLA e etapas de aprovação desse fluxo.",
        f"O volume de entradas cresce ao longo do ano e atinge o pico em {mes_pico} ({int(por_mes.loc[mes_pico,'entradas'])} documentos), exigindo planejamento de capacidade no fim do ano.",
        f"Na referência de 31/12/2025 há {k['vencidos']} documentos vencidos e {k['vencem_3_dias']} vencendo em até 3 dias — a fila de alertas prioriza esses casos por prazo e prioridade.",
    ]
    exportar_dashboard(k, por_area, por_resp, por_mes, por_tipo, alertas, insights)
    exportar_powerbi(k)
    readme = f"""# Projeto de Portfólio — Controle de Documentos e Processos de Backoffice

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

- Base bruta: {len(bruta)} linhas com inconsistências propositais — {dup} duplicados,
  responsáveis nulos, status e prioridades com caixa/espaços inconsistentes, datas em formatos
  mistos e {fora_ordem} conclusões anteriores à entrada.
- Tratamento em Python: deduplicação por ID, padronização de status/prioridade, responsáveis
  nulos marcados como "Não atribuído" ({k['nao_atribuidos']} casos), datas normalizadas,
  conclusões fora de ordem reabertas como "Em andamento" e cálculo de tempo de atendimento,
  cumprimento de SLA e situação de prazo na referência de 31/12/2025.
- Base tratada: **{k['total_documentos']} documentos**, 6 áreas solicitantes, 8 tipos de documento,
  prioridades com SLA de 2 a 15 dias.

## KPIs principais

| Indicador | Valor | Definição |
|---|---|---|
| Documentos no ano | {k['total_documentos']} | Entradas em 2025 |
| Concluídos | {k['concluidos']} ({k['pct_concluidos']}%) | Status final concluído |
| SLA no prazo | {k['sla_no_prazo_pct']}% | Concluídos até o prazo ÷ concluídos |
| Tempo médio / mediano | {k['tempo_medio_dias']} / {k['tempo_mediano_dias']:.0f} dias | Entrada → conclusão |
| Backlog aberto | {k['backlog_abertos']} | Em andamento + pendentes |
| Vencidos / vencem em 3 dias | {k['vencidos']} / {k['vencem_3_dias']} | Alertas na referência 31/12/2025 |
| Taxa de retrabalho | {k['taxa_retrabalho_pct']}% | Devolvidos para correção |
| Cancelados | {k['cancelados']} | Encerrados sem conclusão |

## Insights

""" + "\n".join(f"- {i}" for i in insights) + f"""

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
{k['total_documentos']} documentos de seis áreas. Em Python eu tratei a base bruta, que tinha
duplicados, nulos e datas inconsistentes, e calculei os indicadores: SLA de {k['sla_no_prazo_pct']}%
no prazo, tempo médio de {k['tempo_medio_dias']} dias e retrabalho de {k['taxa_retrabalho_pct']}%.
Em SQL eu analisei produtividade por responsável e retrabalho por área, e montei uma fila de
alertas com os {k['vencidos']} documentos vencidos priorizados. O achado principal foi que
{area_retrab} concentra o maior retrabalho e {resp_backlog} o maior backlog — ou seja, o problema
não é só prazo, é distribuição de fila e qualidade na entrada. Tudo está em dashboard, Excel e
pronto para recriar no Power BI com as medidas DAX que deixei no projeto."

## Limitações honestas

Dados sintéticos com padrões plantados (sobrecarga de um analista, área com mais retrabalho,
crescimento de volume no fim do ano); SLAs e tempos são premissas do exercício, não de uma
empresa real. Não há arquivo .pbix: o Power BI entra via DAX e Power Query prontos para colar.
Este projeto não afirma experiência profissional prévia em backoffice/documentação — ele
demonstra as ferramentas e o raciocínio de controle de processos.
"""
    (RAIZ / "README.md").write_text(readme, encoding="utf-8")
    print(json.dumps(k, ensure_ascii=False, indent=2))
    print("\nInsights:")
    [print("-", i) for i in insights]


if __name__ == "__main__":
    main()
