import streamlit as st
from utils.styles import get_css
from utils.database import get_ultima_carga, get_periodos_disponiveis, get_ultimo_periodo

st.set_page_config(
    page_title="NCCVS — Nefroclínicas",
    page_icon="🏥",
    layout="wide",
    initial_sidebar_state="expanded",
)
st.markdown(get_css(), unsafe_allow_html=True)

pg = st.navigation(
    {
        "": [
            st.Page("pages/0_home.py", title="Início", icon="🏠", default=True),
        ],
        "Análises": [
            st.Page("pages/1_visao_geral.py",     title="Visão Geral",     icon="📊"),
            st.Page("pages/2_por_indicador.py",   title="Por Indicador",   icon="📈"),
            st.Page("pages/3_unidade_detalhe.py", title="Detalhe Unidade", icon="🏥"),
            st.Page("pages/4_operadoras.py",      title="Operadoras",      icon="💊"),
        ],
    }
)

with st.sidebar:
    st.markdown(
        '<div class="sidebar-logo">🏥 NCCVS<br>'
        '<small style="font-size:0.7rem;font-weight:400;">Nefroclínicas</small></div>',
        unsafe_allow_html=True,
    )
    st.markdown("### Filtros")

    periodos = get_periodos_disponiveis()
    TODOS_LABEL = "Todos os períodos"
    if not periodos.empty:
        periodo_opts = [TODOS_LABEL] + periodos["ano_mes_label"].tolist()
        periodo_sel = st.selectbox("Período de referência", periodo_opts, index=1)
    else:
        periodo_sel = get_ultimo_periodo()
    # None sinaliza "todos os períodos" para as páginas e funções de banco
    st.session_state["periodo_sel"] = None if periodo_sel == TODOS_LABEL else periodo_sel

    st.markdown("---")
    st.caption(f"📅 Dados até: **{get_ultima_carga()}**")
    st.caption("IBMEX Consultoria | Nefroclínicas")

pg.run()
