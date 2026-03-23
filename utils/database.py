"""
Acesso ao banco SQLite — adaptado ao schema real de nefroclinicas.db.

Schema key mapping (banco -> dashboard):
  fato_nccvs_mensal.score_nccvs_ajust      -> nccvs_proporcional (alias criado aqui)
  fato_nccvs_mensal.classificacao_nccvs    -> classificacao (alias)
  fato_nccvs_mensal.componentes_ausentes   -> string CSV; flag_X_ausente derivado em Python
  dim_periodo.dt_referencia                -> ano_mes_label (alias)
  dim_unidade: sem coluna 'tipo'/'status' -> filtrado por cob_* ou sem filtro
"""

import sqlite3
import pandas as pd
import streamlit as st
from pathlib import Path
from typing import Optional

DB_PATH = Path(__file__).parent.parent / "nefroclinicas.db"


@st.cache_resource
def get_connection():
    conn = sqlite3.connect(str(DB_PATH), check_same_thread=False)
    conn.execute("PRAGMA journal_mode=WAL")
    return conn


def get_conn():
    return get_connection()


@st.cache_data(ttl=300)
def run_query(sql: str) -> pd.DataFrame:
    conn = get_conn()
    try:
        return pd.read_sql_query(sql, conn)
    except Exception:
        return pd.DataFrame()


def _add_flags(df: pd.DataFrame) -> pd.DataFrame:
    """
    Deriva colunas flag_X_ausente a partir da coluna 'componentes_ausentes' (string CSV).
    Também adiciona 'qtd_componentes_disponiveis' e 'classificacao' (chave interna).
    """
    if df.empty:
        return df

    # Normaliza classificacao
    from utils.constants import CLASSIFICACAO_MAP
    if 'classificacao_nccvs' in df.columns:
        df['classificacao'] = df['classificacao_nccvs'].map(CLASSIFICACAO_MAP).fillna('melhoria')

    # Flags individuais
    componentes = ['sobrevida', 'hospitalizacao', 'fav', 'crbsi', 'transplante']
    ausentes_set = df['componentes_ausentes'].fillna('').apply(
        lambda s: set(x.strip() for x in s.split(',') if x.strip())
    )
    for comp in componentes:
        df[f'flag_{comp}_ausente'] = ausentes_set.apply(lambda s: 1 if comp in s else 0)

    df['qtd_componentes_disponiveis'] = df[[f'flag_{c}_ausente' for c in componentes]].apply(
        lambda row: sum(1 for c in componentes if row[f'flag_{c}_ausente'] == 0), axis=1
    )

    # Alias nccvs_proporcional
    if 'score_nccvs_ajust' in df.columns and 'nccvs_proporcional' not in df.columns:
        df['nccvs_proporcional'] = df['score_nccvs_ajust']

    # Alias ano_mes_label
    if 'dt_referencia' in df.columns and 'ano_mes_label' not in df.columns:
        df['ano_mes_label'] = df['dt_referencia']

    return df


def _classify_from_score(score) -> str:
    """Deriva classificação a partir do score numérico (usado para médias agregadas)."""
    try:
        s = float(score)
    except (TypeError, ValueError):
        return 'melhoria'
    if s >= 85: return 'excelencia'
    if s >= 70: return 'alta_performance'
    if s >= 55: return 'adequada'
    return 'melhoria'


# ── Consultas públicas ──────────────────────────────────────────────────────

def get_periodos_disponiveis() -> pd.DataFrame:
    return run_query("""
        SELECT DISTINCT p.dt_referencia AS ano_mes_label, p.ano, p.mes
        FROM fato_nccvs_mensal n
        JOIN dim_periodo p ON n.id_periodo = p.id_periodo
        WHERE n.score_nccvs_ajust IS NOT NULL
        ORDER BY p.dt_referencia DESC
    """)


def get_ultimo_periodo() -> Optional[str]:
    df = get_periodos_disponiveis()
    return df.iloc[0]['ano_mes_label'] if not df.empty else None


def get_ultima_carga() -> str:
    try:
        df = run_query("SELECT MAX(dt_referencia) AS ultimo FROM dim_periodo")
        return df.iloc[0]['ultimo'] or 'N/A'
    except Exception:
        return 'N/A'


def get_unidades(tipo=None) -> pd.DataFrame:
    """Retorna unidades ativas. 'tipo' ignorado pois dim_unidade não tem coluna tipo."""
    return run_query("""
        SELECT cd_unidade,
               COALESCE(nm_unidade, cd_unidade) AS nm_unidade,
               cidade, estado, ativa
        FROM dim_unidade
        WHERE ativa = 1
        ORDER BY cd_unidade
    """)


def get_ranking_nccvs(tipo_unidade=None, periodo: Optional[str] = None) -> pd.DataFrame:
    # periodo=None → agrega todos os períodos com média
    if periodo is None:
        df = run_query("""
            SELECT
                u.cd_unidade,
                COALESCE(u.nm_unidade, u.cd_unidade)    AS nm_unidade,
                AVG(n.score_nccvs_total)                AS score_nccvs_total,
                AVG(n.score_nccvs_ajust)                AS score_nccvs_ajust,
                NULL                                    AS classificacao_nccvs,
                NULL                                    AS nccvs_confiabilidade,
                ''                                      AS componentes_ausentes,
                AVG(n.pts_sobrevida)                    AS pts_sobrevida,
                AVG(n.pts_hospitalizacao)               AS pts_hospitalizacao,
                AVG(n.pts_fav)                          AS pts_fav,
                AVG(n.pts_crbsi)                        AS pts_crbsi,
                AVG(n.pts_transplante)                  AS pts_transplante,
                AVG(n.vl_mortalidade_pct)               AS vl_mortalidade_pct,
                AVG(n.vl_hospitalizacao_ppy)            AS vl_hospitalizacao_ppy,
                AVG(n.vl_fav_pct)                       AS vl_fav_pct,
                AVG(n.vl_crbsi_rate)                    AS vl_crbsi_rate,
                AVG(n.vl_transplante_pct)               AS vl_transplante_pct,
                'Todos os períodos'                     AS dt_referencia
            FROM fato_nccvs_mensal n
            JOIN dim_unidade u ON n.id_unidade = u.id_unidade
            WHERE n.score_nccvs_ajust IS NOT NULL AND u.ativa = 1
            GROUP BY u.cd_unidade, u.nm_unidade
            ORDER BY AVG(n.score_nccvs_ajust) DESC
        """)
        df = _add_flags(df)
        if not df.empty and 'score_nccvs_ajust' in df.columns:
            df['classificacao'] = df['score_nccvs_ajust'].apply(_classify_from_score)
            df['classificacao_nccvs'] = df['classificacao']
        return df

    df = run_query(f"""
        SELECT
            u.cd_unidade,
            COALESCE(u.nm_unidade, u.cd_unidade)   AS nm_unidade,
            n.score_nccvs_total,
            n.score_nccvs_ajust,
            n.classificacao_nccvs,
            n.nccvs_confiabilidade,
            n.componentes_ausentes,
            n.pts_sobrevida,   n.pts_hospitalizacao, n.pts_fav,
            n.pts_crbsi,       n.pts_transplante,
            n.vl_mortalidade_pct,  n.vl_hospitalizacao_ppy,
            n.vl_fav_pct,         n.vl_crbsi_rate,
            n.vl_transplante_pct,
            p.dt_referencia
        FROM fato_nccvs_mensal n
        JOIN dim_unidade u ON n.id_unidade = u.id_unidade
        JOIN dim_periodo p ON n.id_periodo = p.id_periodo
        WHERE p.dt_referencia = '{periodo}'
          AND u.ativa = 1
        ORDER BY n.score_nccvs_ajust DESC NULLS LAST
    """)

    return _add_flags(df)


def get_evolucao_nccvs(cd_unidade: Optional[str] = None, tipo_unidade=None) -> pd.DataFrame:
    filtro = ""
    if cd_unidade:
        filtro = f"AND u.cd_unidade = '{cd_unidade}'"

    df = run_query(f"""
        SELECT
            u.cd_unidade,
            p.dt_referencia AS ano_mes_label,
            p.ano, p.mes,
            n.score_nccvs_total,
            n.score_nccvs_ajust  AS nccvs_proporcional,
            n.classificacao_nccvs,
            n.nccvs_confiabilidade,
            n.componentes_ausentes,
            n.pts_sobrevida,   n.pts_hospitalizacao, n.pts_fav,
            n.pts_crbsi,       n.pts_transplante
        FROM fato_nccvs_mensal n
        JOIN dim_unidade u ON n.id_unidade = u.id_unidade
        JOIN dim_periodo p ON n.id_periodo = p.id_periodo
        WHERE n.score_nccvs_ajust IS NOT NULL
          AND u.ativa = 1 {filtro}
        ORDER BY u.cd_unidade, p.dt_referencia
    """)

    if df.empty:
        return df

    from utils.constants import CLASSIFICACAO_MAP
    df['classificacao'] = df['classificacao_nccvs'].map(CLASSIFICACAO_MAP).fillna('melhoria')
    return df


def get_comparativo_indicador(componente: str, tipo_unidade=None, periodo: Optional[str] = None) -> pd.DataFrame:
    col_val = {
        'sobrevida':      'n.vl_mortalidade_pct',
        'hospitalizacao': 'n.vl_hospitalizacao_ppy',
        'fav':            'n.vl_fav_pct',
        'crbsi':          'n.vl_crbsi_rate',
        'transplante':    'n.vl_transplante_pct',
    }[componente]
    col_pts = {
        'sobrevida':      'n.pts_sobrevida',
        'hospitalizacao': 'n.pts_hospitalizacao',
        'fav':            'n.pts_fav',
        'crbsi':          'n.pts_crbsi',
        'transplante':    'n.pts_transplante',
    }[componente]

    # periodo=None → média de todos os períodos
    if periodo is None:
        df = run_query(f"""
            SELECT
                u.cd_unidade,
                AVG({col_val})  AS valor,
                AVG({col_pts})  AS pontos,
                ''              AS componentes_ausentes,
                NULL            AS nccvs_confiabilidade,
                'Todos os períodos' AS ano_mes_label
            FROM fato_nccvs_mensal n
            JOIN dim_unidade u ON n.id_unidade = u.id_unidade
            WHERE {col_val} IS NOT NULL AND u.ativa = 1
            GROUP BY u.cd_unidade
            ORDER BY AVG({col_val}) ASC NULLS LAST
        """)
        if not df.empty:
            df['flag_ausente'] = 0
        return df

    if not periodo:
        return pd.DataFrame()

    df = run_query(f"""
        SELECT
            u.cd_unidade,
            {col_val}  AS valor,
            {col_pts}  AS pontos,
            n.componentes_ausentes,
            n.nccvs_confiabilidade,
            p.dt_referencia AS ano_mes_label
        FROM fato_nccvs_mensal n
        JOIN dim_unidade u ON n.id_unidade = u.id_unidade
        JOIN dim_periodo p ON n.id_periodo = p.id_periodo
        WHERE p.dt_referencia = '{periodo}'
          AND u.ativa = 1
        ORDER BY {col_val} ASC NULLS LAST
    """)

    if df.empty:
        return df

    ausentes = df['componentes_ausentes'].fillna('').apply(
        lambda s: set(x.strip() for x in s.split(',') if x.strip())
    )
    df['flag_ausente'] = ausentes.apply(lambda s: 1 if componente in s else 0)
    return df


def get_evolucao_indicador(componente: str, tipo_unidade=None) -> pd.DataFrame:
    col_val = {
        'sobrevida':      'n.vl_mortalidade_pct',
        'hospitalizacao': 'n.vl_hospitalizacao_ppy',
        'fav':            'n.vl_fav_pct',
        'crbsi':          'n.vl_crbsi_rate',
        'transplante':    'n.vl_transplante_pct',
    }[componente]

    df = run_query(f"""
        SELECT
            u.cd_unidade,
            p.dt_referencia AS ano_mes_label,
            {col_val}        AS valor,
            n.componentes_ausentes
        FROM fato_nccvs_mensal n
        JOIN dim_unidade u ON n.id_unidade = u.id_unidade
        JOIN dim_periodo p ON n.id_periodo = p.id_periodo
        WHERE {col_val} IS NOT NULL
          AND u.ativa = 1
        ORDER BY u.cd_unidade, p.dt_referencia
    """)

    if df.empty:
        return df

    ausentes = df['componentes_ausentes'].fillna('').apply(
        lambda s: set(x.strip() for x in s.split(',') if x.strip())
    )
    df['flag_ausente'] = ausentes.apply(lambda s: 1 if componente in s else 0)
    return df


def get_detalhe_unidade(cd_unidade: str) -> pd.DataFrame:
    df = run_query(f"""
        SELECT
            u.cd_unidade,
            COALESCE(u.nm_unidade, u.cd_unidade) AS nm_unidade,
            COALESCE(u.cidade, '')  AS cidade,
            COALESCE(u.estado, '')  AS uf,
            n.score_nccvs_total,
            n.score_nccvs_ajust,
            n.classificacao_nccvs,
            n.nccvs_confiabilidade,
            n.componentes_ausentes,
            n.pts_sobrevida,   n.pts_hospitalizacao, n.pts_fav,
            n.pts_crbsi,       n.pts_transplante,
            n.vl_mortalidade_pct,  n.vl_hospitalizacao_ppy,
            n.vl_fav_pct,         n.vl_crbsi_rate,
            n.vl_transplante_pct,
            n.fl_dados_completos,
            n.qtd_pacientes_total,
            p.dt_referencia AS ano_mes_label
        FROM fato_nccvs_mensal n
        JOIN dim_unidade u ON n.id_unidade = u.id_unidade
        JOIN dim_periodo p ON n.id_periodo = p.id_periodo
        WHERE u.cd_unidade = '{cd_unidade}'
        ORDER BY p.dt_referencia DESC
    """)

    return _add_flags(df)


def get_metricas_clinicas(cd_unidade: str) -> pd.DataFrame:
    return run_query(f"""
        SELECT
            p.dt_referencia AS ano_mes_label,
            m.cd_metrica    AS indicador,
            ROUND(m.vl_media, 2)          AS valor_medio,
            ROUND(m.pct_dentro_meta, 1)   AS pct_meta,
            m.qtd_pacientes               AS total_pacientes
        FROM fato_metrica_clinica m
        JOIN dim_unidade u ON m.id_unidade = u.id_unidade
        JOIN dim_periodo p ON m.id_periodo = p.id_periodo
        WHERE u.cd_unidade = '{cd_unidade}'
        ORDER BY p.dt_referencia DESC, m.cd_metrica
        LIMIT 30
    """)
