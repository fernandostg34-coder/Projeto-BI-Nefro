import streamlit as st
import pandas as pd
from utils.database import get_ranking_nccvs, get_evolucao_nccvs, get_ultimo_periodo
from utils.charts import bar_ranking_nccvs, heatmap_semaforo, line_evolucao_nccvs
from utils.constants import LABELS_COMPONENTES, PESOS_COMPONENTES


_periodo_raw = st.session_state.get('periodo_sel', 'NÃO_DEFINIDO')
todos_periodos = (_periodo_raw is None)
periodo = None if todos_periodos else (_periodo_raw if _periodo_raw != 'NÃO_DEFINIDO' else get_ultimo_periodo())

st.title("Visão Geral — Ranking NCCVS")
if todos_periodos:
    st.info("Exibindo **média de todos os períodos disponíveis**. Use o filtro lateral para selecionar um período específico.")
else:
    st.caption(f"Período de referência: **{periodo}**")

df = get_ranking_nccvs(periodo=periodo)

if df.empty:
    st.warning("Nenhum dado disponível para o período selecionado.")
    st.stop()

# ── KPIs ────────────────────────────────────────────────────────────────────
nccvs_medio     = df['nccvs_proporcional'].mean()
n_alta          = len(df[df['classificacao'].isin(['excelencia', 'alta_performance'])])
n_total         = len(df)
media_cobertura = df['qtd_componentes_disponiveis'].mean()

medias_comp = {}
for comp in LABELS_COMPONENTES:
    col_pts  = f'pts_{comp}'
    col_flag = f'flag_{comp}_ausente'
    if col_pts in df.columns and col_flag in df.columns:
        validos = df[(df[col_flag] == 0) & df[col_pts].notna()]
        peso = PESOS_COMPONENTES[comp]
        medias_comp[comp] = (validos[col_pts].mean() / peso * 100) if not validos.empty else None
    else:
        medias_comp[comp] = None

comp_mais_fraco = min(
    (c for c in LABELS_COMPONENTES if medias_comp.get(c) is not None),
    key=lambda c: medias_comp[c],
    default=None,
)

c1, c2, c3, c4 = st.columns(4)
with c1:
    st.metric("NCCVS Médio da Rede", f"{nccvs_medio:.1f}%")
with c2:
    st.metric("Unidades ≥ Alta Performance", f"{n_alta} de {n_total}")
with c3:
    st.metric(
        "Componente mais fraco",
        LABELS_COMPONENTES.get(comp_mais_fraco, '—') if comp_mais_fraco else '—',
        help="Menor % de aproveitamento médio na rede",
    )
with c4:
    st.metric(
        "Cobertura média de dados",
        f"{media_cobertura:.1f} / 5",
        help="Média de componentes com dados por unidade",
    )

st.divider()

# ── Ranking tabela ────────────────────────────────────────────────────────
st.subheader("Ranking NCCVS — Todas as unidades")

classif_labels = {
    'excelencia':       '🟢 Excelência',
    'alta_performance': '🟢 Alta performance',
    'adequada':         '🟡 Adequada',
    'melhoria':         '🔴 Necessita melhoria',
}


def fmt_pts(row_dict, comp):
    import math
    pts  = row_dict.get(f'pts_{comp}')
    flag = row_dict.get(f'flag_{comp}_ausente', 1)
    if flag != 0:
        return '—'
    try:
        v = float(pts)
    except (TypeError, ValueError):
        return '—'
    if math.isnan(v):
        return '—'
    return f"{v:.1f}" if todos_periodos else str(int(v))


rows = []
for i, row in enumerate(df.itertuples(), 1):
    rd   = row._asdict()
    nome = row.cd_unidade + (' *' if rd.get('qtd_componentes_disponiveis', 5) < 5 else '')
    rows.append({
        '#':           i,
        'Unidade':     nome,
        'NCCVS %':     f"{row.nccvs_proporcional:.1f}%",
        'Classificação': classif_labels.get(rd.get('classificacao', 'melhoria'), rd.get('classificacao', '—')),
        'Sobrevida':   fmt_pts(rd, 'sobrevida'),
        'Hospitaliz.': fmt_pts(rd, 'hospitalizacao'),
        'FAV':         fmt_pts(rd, 'fav'),
        'CRBSI':       fmt_pts(rd, 'crbsi'),
        'Transplante': fmt_pts(rd, 'transplante'),
        'Comp.':       f"{rd.get('qtd_componentes_disponiveis',0)}/5",
        'Conf.':       row.nccvs_confiabilidade,
    })

st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)
st.caption("(*) Score parcial — menos de 5 componentes disponíveis")

st.divider()
st.subheader("Composição do Score NCCVS por Unidade")
st.plotly_chart(bar_ranking_nccvs(df), use_container_width=True)

st.divider()
st.subheader("Semáforo de Componentes")
st.caption("Verde = pontuação alta | Amarelo = intermediário | Vermelho = baixo | Cinza = sem dados")
st.plotly_chart(heatmap_semaforo(df), use_container_width=True)

st.divider()
st.subheader("Evolução do NCCVS ao longo do tempo")
df_evol = get_evolucao_nccvs()
if not df_evol.empty:
    unids = df_evol['cd_unidade'].unique().tolist()
    sel   = st.multiselect("Unidades", unids, default=unids[:min(6, len(unids))])
    st.plotly_chart(
        line_evolucao_nccvs(df_evol, unidades_selecionadas=sel or unids),
        use_container_width=True,
    )
else:
    st.info("Histórico não disponível.")
