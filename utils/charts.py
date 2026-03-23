import plotly.graph_objects as go
import plotly.express as px
import pandas as pd
from typing import Optional
from utils.constants import CORES_COMPONENTES, LABELS_COMPONENTES, PESOS_COMPONENTES

LAYOUT_BASE = dict(
    font=dict(family="sans-serif", size=12, color="#1B3A5C"),
    paper_bgcolor="rgba(0,0,0,0)",
    plot_bgcolor="rgba(0,0,0,0)",
    margin=dict(l=10, r=20, t=40, b=10),
    hoverlabel=dict(bgcolor="white", font_size=12, bordercolor="#ccc"),
)


def bar_ranking_nccvs(df: pd.DataFrame) -> go.Figure:
    """Barra empilhada horizontal — pontos por componente para cada unidade."""
    componentes = ['sobrevida', 'hospitalizacao', 'fav', 'crbsi', 'transplante']
    fig = go.Figure()

    for comp in componentes:
        col_pts  = f'pts_{comp}'
        col_flag = f'flag_{comp}_ausente'
        vals = []
        for _, row in df.iterrows():
            pts  = row.get(col_pts)
            flag = row.get(col_flag, 1)
            vals.append(pts if (pts is not None and flag == 0) else 0)

        fig.add_trace(go.Bar(
            name=LABELS_COMPONENTES[comp],
            y=df['cd_unidade'].tolist(),
            x=vals,
            orientation='h',
            marker_color=CORES_COMPONENTES[comp],
            text=[str(int(v)) if v > 0 else '' for v in vals],
            textposition='inside',
            textfont=dict(color='white', size=10),
            hovertemplate=f'{LABELS_COMPONENTES[comp]}: %{{x:.0f}} pts<extra></extra>',
        ))

    for x_val, lbl, cor in [
        (55, 'Adequada',   '#FFC107'),
        (70, 'Alta perf.', '#4CAF50'),
        (85, 'Excelência', '#1B7A3D'),
    ]:
        fig.add_vline(
            x=x_val, line_dash="dash", line_color=cor, opacity=0.6,
            annotation_text=lbl, annotation_position="top",
            annotation_font_size=9, annotation_font_color=cor,
        )

    fig.update_layout(
        **LAYOUT_BASE,
        barmode='stack',
        xaxis_range=[0, 105],
        xaxis_title="Pontos NCCVS",
        legend=dict(orientation='h', yanchor='bottom', y=1.02, xanchor='right', x=1),
        height=max(300, len(df) * 45 + 100),
    )
    return fig


def heatmap_semaforo(df: pd.DataFrame) -> go.Figure:
    """Heatmap semáforo de % aproveitamento por componente."""
    componentes = ['sobrevida', 'hospitalizacao', 'fav', 'crbsi', 'transplante']
    pesos = [PESOS_COMPONENTES[c] for c in componentes]
    z, texts, hovers = [], [], []

    for _, row in df.iterrows():
        zr, tr, hr = [], [], []
        for comp, peso in zip(componentes, pesos):
            pts  = row.get(f'pts_{comp}')
            flag = row.get(f'flag_{comp}_ausente', 1)
            try:
                pts_f = float(pts) if pts is not None else None
            except (TypeError, ValueError):
                pts_f = None
            import math
            if flag == 1 or pts_f is None or math.isnan(pts_f):
                zr.append(-1)
                tr.append('—')
                hr.append('Sem dados')
            else:
                pct = pts_f / peso * 100
                zr.append(pct)
                tr.append(f"{pts_f:.1f}")
                hr.append(f"{LABELS_COMPONENTES[comp]}: {pts_f:.1f}/{peso} pts")
        z.append(zr)
        texts.append(tr)
        hovers.append(hr)

    colorscale = [
        [0,    '#E0E0E0'],
        [0.01, '#D32F2F'],
        [0.55, '#FFC107'],
        [0.70, '#4CAF50'],
        [1,    '#1B7A3D'],
    ]
    fig = go.Figure(go.Heatmap(
        z=z,
        x=[LABELS_COMPONENTES[c] for c in componentes],
        y=df['cd_unidade'].tolist(),
        text=texts,
        texttemplate='%{text}',
        hovertext=hovers,
        hoverinfo='text',
        colorscale=colorscale,
        zmin=-1, zmax=100,
        showscale=False,
    ))
    fig.update_layout(
        **LAYOUT_BASE,
        height=max(250, len(df) * 40 + 80),
        xaxis=dict(side='top'),
    )
    return fig


def radar_unidade(df_unidade: pd.DataFrame, df_rede: Optional[pd.DataFrame] = None) -> go.Figure:
    """Radar de perfil NCCVS para uma unidade vs média da rede."""
    componentes = ['sobrevida', 'hospitalizacao', 'fav', 'crbsi', 'transplante']
    pesos  = [PESOS_COMPONENTES[c] for c in componentes]
    labels = [LABELS_COMPONENTES[c] for c in componentes] + [LABELS_COMPONENTES[componentes[0]]]

    if df_unidade.empty:
        return go.Figure()

    row = df_unidade.iloc[0]
    vals = []
    for comp, peso in zip(componentes, pesos):
        pts  = row.get(f'pts_{comp}')
        flag = row.get(f'flag_{comp}_ausente', 1)
        vals.append((pts / peso * 100) if (pts is not None and flag == 0) else 0)
    vals_c = vals + [vals[0]]

    fig = go.Figure()
    fig.add_trace(go.Scatterpolar(
        r=vals_c, theta=labels, fill='toself',
        name=str(row.get('cd_unidade', '')),
        line_color='#1B3A5C',
        fillcolor='rgba(27,58,92,0.2)',
        hovertemplate='%{theta}: %{r:.0f}%<extra></extra>',
    ))

    if df_rede is not None and not df_rede.empty:
        rede_vals = []
        for comp, peso in zip(componentes, pesos):
            col_pts  = f'pts_{comp}'
            col_flag = f'flag_{comp}_ausente'
            if col_pts in df_rede.columns and col_flag in df_rede.columns:
                validos = df_rede[(df_rede[col_flag] == 0) & df_rede[col_pts].notna()]
                rede_vals.append((validos[col_pts].mean() / peso * 100) if not validos.empty else 0)
            else:
                rede_vals.append(0)
        rede_c = rede_vals + [rede_vals[0]]
        fig.add_trace(go.Scatterpolar(
            r=rede_c, theta=labels,
            name='Média da rede',
            line_color='#4A90D9', line_dash='dash', fill='none',
            hovertemplate='%{theta}: %{r:.0f}%<extra></extra>',
        ))

    fig.update_layout(
        **LAYOUT_BASE,
        polar=dict(radialaxis=dict(range=[0, 100], ticksuffix='%', tickfont_size=9)),
        legend=dict(x=0.8, y=1.1),
        height=380,
    )
    return fig


def line_evolucao_nccvs(df: pd.DataFrame, unidades_selecionadas=None) -> go.Figure:
    """Linha temporal do NCCVS por unidade com faixas de classificação."""
    if unidades_selecionadas:
        df = df[df['cd_unidade'].isin(unidades_selecionadas)]

    fig = go.Figure()

    # Faixas de fundo
    for y0, y1, cor, lbl in [
        (0,  55, '#FFEBEE', 'Melhoria'),
        (55, 70, '#FFFDE7', 'Adequada'),
        (70, 85, '#E8F5E9', 'Alta perf.'),
        (85, 101,'#C8E6C9', 'Excelência'),
    ]:
        fig.add_hrect(
            y0=y0, y1=y1, fillcolor=cor, opacity=0.3, line_width=0, layer='below',
            annotation_text=lbl, annotation_position='left',
            annotation_font_size=9, annotation_font_color='#666',
        )

    cores_px = px.colors.qualitative.Set2
    col_score = 'nccvs_proporcional' if 'nccvs_proporcional' in df.columns else 'score_nccvs_ajust'
    col_label = 'ano_mes_label' if 'ano_mes_label' in df.columns else 'dt_referencia'

    for i, (cd, grupo) in enumerate(df.groupby('cd_unidade')):
        fig.add_trace(go.Scatter(
            x=grupo[col_label],
            y=grupo[col_score],
            mode='lines+markers',
            name=cd,
            line_color=cores_px[i % len(cores_px)],
            hovertemplate=f'<b>{cd}</b><br>%{{x}}<br>NCCVS: %{{y:.1f}}%<extra></extra>',
        ))

    fig.update_layout(
        **LAYOUT_BASE,
        yaxis=dict(range=[0, 105], title='NCCVS (%)'),
        xaxis_title='Mês',
        legend=dict(orientation='h', yanchor='bottom', y=1.02),
        height=380,
    )
    return fig


def bar_comparativo(df: pd.DataFrame, componente: str) -> go.Figure:
    """Barra horizontal com valores do indicador por unidade."""
    df_ok = df[df['flag_ausente'] == 0].dropna(subset=['valor']).copy()
    if df_ok.empty:
        return go.Figure()

    fig = go.Figure(go.Bar(
        x=df_ok['valor'],
        y=df_ok['cd_unidade'],
        orientation='h',
        marker_color=CORES_COMPONENTES.get(componente, '#4A90D9'),
        text=[f"{v:.1f}" for v in df_ok['valor']],
        textposition='outside',
        hovertemplate='<b>%{y}</b><br>%{x:.2f}<extra></extra>',
    ))

    unidade_eixo = {
        'sobrevida':      'Mortalidade anual (%)',
        'hospitalizacao': 'Internações/pac-ano',
        'fav':            '% pacientes com FAV',
        'crbsi':          'CRBSI /1000 cateter-dias',
        'transplante':    '% elegíveis listados TX',
    }.get(componente, '')

    fig.update_layout(
        **LAYOUT_BASE,
        xaxis_title=unidade_eixo,
        height=max(250, len(df_ok) * 40 + 80),
    )
    return fig


def line_evolucao_indicador(df: pd.DataFrame, componente: str) -> go.Figure:
    """Linha temporal de um indicador clínico por unidade."""
    fig = go.Figure()
    cores_px = px.colors.qualitative.Set2
    col_label = 'ano_mes_label' if 'ano_mes_label' in df.columns else 'dt_referencia'

    for i, (cd, grupo) in enumerate(df.groupby('cd_unidade')):
        ok = grupo[grupo['flag_ausente'] == 0].dropna(subset=['valor'])
        if ok.empty:
            continue
        fig.add_trace(go.Scatter(
            x=ok[col_label],
            y=ok['valor'],
            mode='lines+markers',
            name=cd,
            line_color=cores_px[i % len(cores_px)],
            hovertemplate=f'<b>{cd}</b><br>%{{x}}<br>%{{y:.2f}}<extra></extra>',
        ))

    fig.update_layout(
        **LAYOUT_BASE,
        xaxis_title='Mês',
        legend=dict(orientation='h', yanchor='bottom', y=1.02),
        height=350,
    )
    return fig
