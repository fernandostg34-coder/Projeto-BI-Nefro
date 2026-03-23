import streamlit as st

st.title("Nefroclínicas — Sistema de Valor NCCVS")
st.markdown("""
**Nefro Chronic Care Value Score (NCCVS)** — Monitoramento integrado de qualidade clínica
para clínicas de diálise crônica.

Navegue pelo menu lateral para acessar as análises.
""")

c1, c2, c3 = st.columns(3)
with c1:
    st.info(
        "**Escala NCCVS**\n\n"
        "🟢 ≥85% Excelência clínica\n"
        "🟢 70–84% Alta performance\n"
        "🟡 55–69% Adequada\n"
        "🔴 <55% Necessita melhoria"
    )
with c2:
    st.info(
        "**Componentes**\n\n"
        "• Sobrevida — 30 pts\n"
        "• Hospitalização — 30 pts\n"
        "• Acesso Vascular (FAV) — 10 pts\n"
        "• Infecção (CRBSI) — 10 pts\n"
        "• Transplante — 20 pts"
    )
with c3:
    st.info(
        "**Nota sobre scores parciais**\n\n"
        "Unidades marcadas com (*) têm menos de 5 componentes disponíveis. "
        "A classificação usa escala proporcional ao máximo possível."
    )
