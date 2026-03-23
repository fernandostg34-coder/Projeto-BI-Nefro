import streamlit as st
import pandas as pd
import plotly.graph_objects as go
from utils.database import get_ranking_nccvs, get_ultimo_periodo
from utils.charts import bar_ranking_nccvs
from utils.constants import (
    CORES_CLASSIFICACAO, CLASSIFICACAO_LABEL,
    LABELS_COMPONENTES, PESOS_COMPONENTES,
)


_periodo_raw = st.session_state.get('periodo_sel', 'NÃO_DEFINIDO')
todos_periodos = (_periodo_raw is None)
periodo = None if todos_periodos else (_periodo_raw if _periodo_raw != 'NÃO_DEFINIDO' else get_ultimo_periodo())
periodo_label  = "Todos os períodos (média)" if todos_periodos else periodo

df = get_ranking_nccvs(periodo=periodo)

st.markdown(f"""
<div style="text-align:center;padding:20px 0 10px 0;">
    <h1 style="color:#1B3A5C;font-size:2rem;margin-bottom:4px;">
        Nefro Chronic Care Value Score
    </h1>
    <h2 style="color:#4A90D9;font-size:1.2rem;font-weight:400;">
        Nefroclínicas — {periodo_label}
    </h2>
</div>
""", unsafe_allow_html=True)
st.divider()

if df.empty:
    st.warning("Sem dados disponíveis.")
    st.stop()

nccvs_medio = df['nccvs_proporcional'].mean()
if nccvs_medio >= 85:   classif_rede = 'excelencia'
elif nccvs_medio >= 70: classif_rede = 'alta_performance'
elif nccvs_medio >= 55: classif_rede = 'adequada'
else:                   classif_rede = 'melhoria'
cor = CORES_CLASSIFICACAO[classif_rede]

col_score, col_dest = st.columns([1, 2])
with col_score:
    st.markdown(f"""
    <div style="background:{cor};color:white;border-radius:16px;padding:32px;text-align:center;">
        <div style="font-size:0.9rem;opacity:0.9;text-transform:uppercase;letter-spacing:1px;">
            Score médio da rede
        </div>
        <div style="font-size:4rem;font-weight:800;line-height:1.1;">{nccvs_medio:.1f}</div>
        <div style="font-size:1.1rem;margin-top:4px;">{CLASSIFICACAO_LABEL[classif_rede]}</div>
    </div>
    """, unsafe_allow_html=True)

with col_dest:
    st.markdown("#### Destaques")
    n_alta  = len(df[df['classificacao'].isin(['excelencia', 'alta_performance'])])
    n_total = len(df)

    hosp_ok    = df[(df['flag_hospitalizacao_ausente'] == 0) & df['vl_hospitalizacao_ppy'].notna()]
    hosp_media = hosp_ok['vl_hospitalizacao_ppy'].mean() if not hosp_ok.empty else None
    fav_ok     = df[(df['flag_fav_ausente'] == 0) & df['vl_fav_pct'].notna()]
    fav_media  = fav_ok['vl_fav_pct'].mean() if not fav_ok.empty else None

    c1, c2, c3 = st.columns(3)
    with c1:
        st.metric(f"{n_alta}/{n_total} unidades", "Alta Performance ou Excelência")
    with c2:
        st.metric(
            f"{hosp_media:.2f}" if hosp_media is not None else "—",
            "Internações/pac-ano",
            "Benchmark: 1,0",
        )
    with c3:
        st.metric(
            f"{fav_media:.0f}%" if fav_media is not None else "—",
            "FAV prevalente",
            "Meta: ≥65%",
        )

st.divider()
col_radar, col_msg = st.columns([1, 1])

with col_radar:
    st.markdown("#### Perfil de qualidade da rede")
    componentes = list(PESOS_COMPONENTES.keys())
    pesos       = list(PESOS_COMPONENTES.values())
    labels      = [LABELS_COMPONENTES[c] for c in componentes]

    vals_rede = []
    for comp, peso in zip(componentes, pesos):
        col_pts  = f'pts_{comp}'
        col_flag = f'flag_{comp}_ausente'
        if col_pts in df.columns and col_flag in df.columns:
            validos = df[(df[col_flag] == 0) & df[col_pts].notna()]
            vals_rede.append(
                (validos[col_pts].mean() / peso * 100) if not validos.empty else 0
            )
        else:
            vals_rede.append(0)

    benchmark = [60, 65, 60, 70, 40]
    labels_c  = labels + [labels[0]]

    fig = go.Figure()
    fig.add_trace(go.Scatterpolar(
        r=vals_rede + [vals_rede[0]], theta=labels_c, fill='toself',
        name='Nefroclínicas', line_color='#1B3A5C', fillcolor='rgba(27,58,92,0.25)',
    ))
    fig.add_trace(go.Scatterpolar(
        r=benchmark + [benchmark[0]], theta=labels_c,
        name='Benchmark mercado', line_color='#9E9E9E', line_dash='dot', fill='none',
    ))
    fig.update_layout(
        polar=dict(radialaxis=dict(range=[0, 100], ticksuffix='%', tickfont_size=9)),
        legend=dict(x=0.75, y=1.1),
        height=360,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        margin=dict(l=20, r=20, t=40, b=20),
    )
    st.plotly_chart(fig, use_container_width=True)

with col_msg:
    st.markdown("#### Mensagem estratégica")
    msg = st.text_area(
        "",
        "O modelo de cuidado crônico da Nefroclínicas demonstra redução consistente de "
        "hospitalizações, aumento no acesso ao transplante renal e controle de infecções, "
        "gerando valor clínico mensurável para pacientes e operadoras parceiras.",
        height=130,
    )
    st.markdown(
        f'<div style="background:#F0F4F8;border-left:4px solid #1B3A5C;padding:16px;'
        f'border-radius:0 8px 8px 0;margin-top:10px;"><em>"{msg}"</em></div>',
        unsafe_allow_html=True,
    )

st.divider()
st.markdown("#### Ranking das unidades")
st.plotly_chart(bar_ranking_nccvs(df), use_container_width=True)

csv = df[[
    'cd_unidade', 'nccvs_proporcional', 'classificacao_nccvs',
    'pts_sobrevida', 'pts_hospitalizacao', 'pts_fav', 'pts_crbsi', 'pts_transplante',
]].to_csv(index=False).encode('utf-8')
st.download_button(
    "📥 Exportar dados (CSV)",
    data=csv,
    file_name=f"nccvs_{periodo_label.replace(' ', '_')}.csv",
    mime="text/csv",
)
