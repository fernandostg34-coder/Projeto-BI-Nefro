import streamlit as st
import plotly.graph_objects as go
from utils.database import (
    get_detalhe_unidade, get_ranking_nccvs,
    get_metricas_clinicas, get_ultimo_periodo, get_unidades,
)
from utils.charts import radar_unidade, line_evolucao_nccvs
from utils.constants import (
    CORES_CLASSIFICACAO, CLASSIFICACAO_LABEL,
    LABELS_COMPONENTES, PESOS_COMPONENTES,
)


periodo = st.session_state.get('periodo_sel') or get_ultimo_periodo()

st.title("Detalhe por Unidade")

df_unids = get_unidades()
if df_unids.empty:
    st.warning("Nenhuma unidade disponível.")
    st.stop()

cd_sel   = st.selectbox("Selecionar unidade", df_unids['cd_unidade'].tolist())
df_hist  = get_detalhe_unidade(cd_sel)

if df_hist.empty:
    st.warning(f"Sem dados para {cd_sel}.")
    st.stop()

row     = df_hist.iloc[0]
row_ant = df_hist.iloc[1] if len(df_hist) > 1 else None

# ── Card principal ─────────────────────────────────────────────────────────
col_score, col_info = st.columns([1, 2])
with col_score:
    classif  = row.get('classificacao', 'melhoria')
    cor      = CORES_CLASSIFICACAO.get(classif, '#666')
    nccvs    = float(row.get('nccvs_proporcional', 0) or 0)
    delta_txt = ""
    if row_ant is not None and row_ant.get('nccvs_proporcional') is not None:
        diff      = nccvs - float(row_ant['nccvs_proporcional'])
        sinal     = '▲ +' if diff > 0 else '▼ '
        delta_txt = (
            f"<div style='font-size:0.9rem;margin-top:6px;'>"
            f"{sinal}{abs(diff):.1f}% vs mês anterior</div>"
        )
    st.markdown(f"""
    <div style="background:{cor};color:white;border-radius:16px;padding:24px;text-align:center;">
        <div style="font-size:3rem;font-weight:800;">{nccvs:.1f}%</div>
        <div style="font-size:1rem;margin-top:4px;">{CLASSIFICACAO_LABEL.get(classif,'')}</div>
        <div style="font-size:0.85rem;margin-top:6px;opacity:0.9;">
            {row.get('qtd_componentes_disponiveis',0)}/5 componentes
        </div>
        {delta_txt}
    </div>
    """, unsafe_allow_html=True)

with col_info:
    nm  = row.get('nm_unidade', cd_sel)
    uf  = row.get('uf', '')
    cid = row.get('cidade', '')
    loc = f" — {cid}/{uf}" if cid or uf else ''
    st.markdown(f"### {nm}{loc}")
    st.markdown(f"**Período:** {row.get('ano_mes_label', 'N/A')}")

    conf     = row.get('nccvs_confiabilidade', 'parcial') or 'parcial'
    conf_lbl = {
        'completo': '✅ Completo (5/5)',
        'alto':     '🔵 Alto (4/5)',
        'parcial':  '🟡 Parcial (3/5)',
        'baixo':    '⚠️ Baixo (≤2/5)',
    }.get(conf, conf)
    st.markdown(f"**Confiabilidade:** {conf_lbl}")

    ausentes = [
        LABELS_COMPONENTES[c]
        for c in ['sobrevida', 'hospitalizacao', 'fav', 'crbsi', 'transplante']
        if row.get(f'flag_{c}_ausente') == 1
    ]
    if ausentes:
        st.warning(f"Sem dados: **{', '.join(ausentes)}**")

st.divider()

# ── Radar + Componentes ────────────────────────────────────────────────────
col_radar, col_cards = st.columns([1, 2])
df_rede = get_ranking_nccvs(periodo=periodo)

with col_radar:
    st.subheader("Perfil NCCVS")
    st.plotly_chart(radar_unidade(df_hist.head(1), df_rede), use_container_width=True)

with col_cards:
    st.subheader("Componentes do Score")
    componentes_pesos = [
        ('sobrevida',      30),
        ('hospitalizacao', 30),
        ('fav',            10),
        ('crbsi',          10),
        ('transplante',    20),
    ]

    for comp, peso in componentes_pesos:
        pts  = row.get(f'pts_{comp}')
        val  = row.get(f'vl_{comp}' if comp not in ('sobrevida', 'hospitalizacao', 'fav', 'crbsi', 'transplante') else {
            'sobrevida':      'vl_mortalidade_pct',
            'hospitalizacao': 'vl_hospitalizacao_ppy',
            'fav':            'vl_fav_pct',
            'crbsi':          'vl_crbsi_rate',
            'transplante':    'vl_transplante_pct',
        }[comp])
        flag = row.get(f'flag_{comp}_ausente', 1)

        if flag == 1 or pts is None:
            st.markdown(f"**{LABELS_COMPONENTES[comp]}** ({peso} pts) — _Sem dados_")
            st.progress(0)
            continue

        pct = pts / peso * 100
        if pct >= 85:   cor_c = '#1B7A3D'
        elif pct >= 70: cor_c = '#4CAF50'
        elif pct >= 55: cor_c = '#FFC107'
        else:           cor_c = '#D32F2F'

        val_fmt = {
            'sobrevida':      f"Mortalidade: {val:.1f}%"        if val is not None else '—',
            'hospitalizacao': f"Internações PPY: {val:.2f}"     if val is not None else '—',
            'fav':            f"FAV: {val:.1f}%"                if val is not None else '—',
            'crbsi':          f"CRBSI/1000: {val:.2f}"          if val is not None else '—',
            'transplante':    f"TX listados: {val:.1f}%"        if val is not None else '—',
        }.get(comp, '—')

        delta_comp = ""
        if row_ant is not None:
            pts_ant = row_ant.get(f'pts_{comp}')
            if pts_ant is not None:
                d = int(pts) - int(pts_ant)
                delta_comp = f" ({'▲+' if d > 0 else '▼'}{abs(d)})"

        col_a, col_b = st.columns([4, 1])
        with col_a:
            st.markdown(f"**{LABELS_COMPONENTES[comp]}** — {val_fmt}{delta_comp}")
            st.progress(int(pct))
        with col_b:
            st.markdown(
                f"<span style='color:{cor_c};font-size:1.4rem;font-weight:700;'>{int(pts)}</span>",
                unsafe_allow_html=True,
            )

st.divider()
st.subheader("Evolução Histórica do NCCVS")
if len(df_hist) > 1:
    st.plotly_chart(line_evolucao_nccvs(df_hist), use_container_width=True)
else:
    st.info("Apenas 1 período disponível.")

df_met = get_metricas_clinicas(cd_sel)
if not df_met.empty:
    st.subheader("Indicadores Clínicos Complementares")
    st.caption("_Não compõem o NCCVS — apenas acompanhamento_")
    st.dataframe(df_met, use_container_width=True, hide_index=True)
