import streamlit as st
from utils.database import get_comparativo_indicador, get_evolucao_indicador, get_ultimo_periodo
from utils.charts import bar_comparativo, line_evolucao_indicador
from utils.constants import LABELS_COMPONENTES, PESOS_COMPONENTES


_periodo_raw = st.session_state.get('periodo_sel', 'NÃO_DEFINIDO')
todos_periodos = (_periodo_raw is None)
periodo = None if todos_periodos else (_periodo_raw if _periodo_raw != 'NÃO_DEFINIDO' else get_ultimo_periodo())

st.title("Análise por Indicador")
if todos_periodos:
    st.info("Exibindo **média de todos os períodos**. Use o filtro lateral para selecionar um período específico.")

INFOS = {
    'sobrevida': {
        'desc':    'Taxa de mortalidade anual (rolling 12 meses)',
        'formula': 'Óbitos 12m ÷ Pacientes ativos médios × 100',
        'bench':   'Benchmark HD: 15–20%',
        'unidade': '%',
        'natureza':'↓ melhor',
        'faixas':  [('≤12%', 30), ('13–15%', 25), ('16–18%', 20), ('>18%', 10)],
    },
    'hospitalizacao': {
        'desc':    'Hospitalizações por paciente-ano (rolling 12 meses)',
        'formula': 'Internações 12m ÷ Pacientes ativos médios',
        'bench':   'Benchmark: ≈1,0/pac-ano',
        'unidade': 'intern./pac-ano',
        'natureza':'↓ melhor',
        'faixas':  [('≤0,7', 30), ('0,7–0,9', 25), ('1,0–1,2', 18), ('>1,2', 10)],
    },
    'fav': {
        'desc':    '% pacientes HD com fístula arteriovenosa (FAV) prevalente',
        'formula': 'Pacientes com FAV ÷ Total pacientes HD × 100',
        'bench':   'Meta KDOQI: ≥65%',
        'unidade': '%',
        'natureza':'↑ melhor',
        'faixas':  [('≥70%', 10), ('60–69%', 8), ('50–59%', 5), ('<50%', 2)],
    },
    'crbsi': {
        'desc':    'Infecção de corrente sanguínea associada a cateter /1000 cateter-dias',
        'formula': 'Episódios bacteremia cateter ÷ Cateter-dias × 1000',
        'bench':   'Meta CDC: ≤1,0/1000 cateter-dias',
        'unidade': '/1000 cateter-dias',
        'natureza':'↓ melhor',
        'faixas':  [('≤0,5', 10), ('0,5–1,0', 8), ('1,0–2,0', 5), ('>2,0', 2)],
    },
    'transplante': {
        'desc':    '% pacientes elegíveis (≤65 anos) inscritos em lista de transplante',
        'formula': 'Inscritos em lista TX ÷ Pacientes elegíveis × 100',
        'bench':   'Benchmark: 20–30%',
        'unidade': '%',
        'natureza':'↑ melhor',
        'faixas':  [('≥40%', 20), ('30–39%', 15), ('20–29%', 10), ('<20%', 5)],
    },
}

tab_nomes  = ['📉 Sobrevida', '🏥 Hospitalização', '💉 FAV', '🦠 CRBSI', '🔗 Transplante']
componentes = list(INFOS.keys())
tabs = st.tabs(tab_nomes)

for tab, comp in zip(tabs, componentes):
    with tab:
        info = INFOS[comp]
        peso = PESOS_COMPONENTES[comp]

        col_a, col_b = st.columns([2, 1])
        with col_a:
            st.markdown(f"**{info['desc']}**")
            st.caption(f"📐 `{info['formula']}`")
            st.caption(f"📊 {info['bench']} | 🎯 {info['natureza']} | Peso: **{peso} pts**")
        with col_b:
            st.markdown("**Pontuação:**")
            for faixa, pts in info['faixas']:
                st.markdown(f"- {faixa} → **{pts} pts**")

        st.divider()
        df_comp = get_comparativo_indicador(comp, periodo=periodo)

        if df_comp.empty or df_comp['flag_ausente'].all():
            st.warning(f"Sem dados de {LABELS_COMPONENTES[comp]} para o período selecionado.")
        else:
            col_g, col_t = st.columns([3, 2])
            with col_g:
                st.markdown("**Comparativo entre unidades**")
                st.plotly_chart(bar_comparativo(df_comp, comp), use_container_width=True)
            with col_t:
                st.markdown("**Tabela**")
                df_ok = df_comp[df_comp['flag_ausente'] == 0].copy()
                if not df_ok.empty:
                    df_ok['Valor']  = df_ok['valor'].apply(lambda v: f"{v:.2f}" if v is not None else '—')
                    df_ok['Pontos'] = df_ok['pontos'].apply(
                        lambda p: f"{int(p)}/{peso}" if p is not None else '—'
                    )
                    st.dataframe(
                        df_ok[['cd_unidade', 'Valor', 'Pontos']].rename(
                            columns={'cd_unidade': 'Unidade'}
                        ),
                        use_container_width=True,
                        hide_index=True,
                    )

        st.divider()
        st.markdown("**Evolução temporal**")
        df_evol = get_evolucao_indicador(comp)
        if not df_evol.empty:
            st.plotly_chart(line_evolucao_indicador(df_evol, comp), use_container_width=True)
        else:
            st.info("Histórico não disponível.")
