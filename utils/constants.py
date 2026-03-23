# Mapeamento de classificacao_nccvs (texto do banco) -> chave interna
CLASSIFICACAO_MAP = {
    'Excelência clínica':    'excelencia',
    'Alta performance':      'alta_performance',
    'Performance adequada':  'adequada',
    'Necessita melhoria':    'melhoria',
}

# Chave interna -> texto legível
CLASSIFICACAO_LABEL = {
    'excelencia':       'Excelência clínica',
    'alta_performance': 'Alta performance',
    'adequada':         'Performance adequada',
    'melhoria':         'Necessita melhoria',
}

CORES_CLASSIFICACAO = {
    'excelencia':       '#1B7A3D',
    'alta_performance': '#4CAF50',
    'adequada':         '#FFC107',
    'melhoria':         '#D32F2F',
}

CORES_COMPONENTES = {
    'sobrevida':      '#1B3A5C',
    'hospitalizacao': '#4A90D9',
    'fav':            '#2E7D32',
    'crbsi':          '#F57C00',
    'transplante':    '#7B1FA2',
}

LABELS_COMPONENTES = {
    'sobrevida':      'Sobrevida',
    'hospitalizacao': 'Hospitalização',
    'fav':            'Acesso Vascular (FAV)',
    'crbsi':          'Infecção (CRBSI)',
    'transplante':    'Transplante',
}

PESOS_COMPONENTES = {
    'sobrevida':      30,
    'hospitalizacao': 30,
    'fav':            10,
    'crbsi':          10,
    'transplante':    20,
}

# Colunas de valor no banco (schema real)
VALOR_COLS = {
    'sobrevida':      'vl_mortalidade_pct',
    'hospitalizacao': 'vl_hospitalizacao_ppy',
    'fav':            'vl_fav_pct',
    'crbsi':          'vl_crbsi_rate',
    'transplante':    'vl_transplante_pct',
}

# Colunas de pontos no banco (schema real)
PONTOS_COLS = {
    'sobrevida':      'pts_sobrevida',
    'hospitalizacao': 'pts_hospitalizacao',
    'fav':            'pts_fav',
    'crbsi':          'pts_crbsi',
    'transplante':    'pts_transplante',
}

CONFIABILIDADE_ORDEM = {'completo': 1, 'alto': 2, 'parcial': 3, 'baixo': 4}
