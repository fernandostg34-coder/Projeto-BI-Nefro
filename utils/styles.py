def get_css():
    return """
    <style>
    #MainMenu {visibility: hidden;}
    footer {visibility: hidden;}
    [data-testid="stDecoration"] {display: none;}
    [data-testid="stStatusWidget"] {display: none;}
    [data-testid="stAppDeployButton"] {display: none;}
    [data-testid="stMainMenu"] {display: none;}

    .kpi-card {
        background: white;
        border-radius: 12px;
        padding: 20px;
        box-shadow: 0 2px 8px rgba(27,58,92,0.1);
        text-align: center;
        margin-bottom: 10px;
    }
    .kpi-value { font-size: 2.2rem; font-weight: 700; color: #1B3A5C; line-height: 1.2; }
    .kpi-label { font-size: 0.85rem; color: #666; margin-top: 4px; }

    .badge-excelencia { background:#1B7A3D;color:white;padding:3px 10px;border-radius:12px;font-size:0.78rem;font-weight:600; }
    .badge-alta       { background:#4CAF50;color:white;padding:3px 10px;border-radius:12px;font-size:0.78rem;font-weight:600; }
    .badge-adequada   { background:#FFC107;color:#333;padding:3px 10px;border-radius:12px;font-size:0.78rem;font-weight:600; }
    .badge-melhoria   { background:#D32F2F;color:white;padding:3px 10px;border-radius:12px;font-size:0.78rem;font-weight:600; }

    .sidebar-logo {
        font-size: 1.4rem; font-weight: 800; color: #1B3A5C;
        text-align: center; padding: 10px 0 20px 0;
        border-bottom: 2px solid #E8EDF2; margin-bottom: 20px;
    }
    </style>
    """
