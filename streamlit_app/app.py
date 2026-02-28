"""
PharmaHR Agent — Application Streamlit.

Interface utilisateur principale avec navigation multi-pages.
Thème pharmacie (vert/blanc/bleu).
"""

from __future__ import annotations

import streamlit as st
import sys
from pathlib import Path

# Ajouter le répertoire racine au path
ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.services.database_service import db_service

# ─────────────────────────── Configuration de la page ────────────────────────
st.set_page_config(
    page_title="PharmaHR Agent — Assistant RH Intelligent",
    page_icon="💊",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ─────────────────────────── CSS Personnalisé ────────────────────────────────
st.markdown("""
<style>
    /* Palette pharmacie */
    :root {
        --pharma-green: #2E7D32;
        --pharma-green-light: #4CAF50;
        --pharma-blue: #1565C0;
        --pharma-white: #FAFAFA;
        --pharma-gray: #F5F5F5;
    }

    /* Header principal */
    .main-header {
        background: linear-gradient(135deg, #2E7D32 0%, #1565C0 100%);
        padding: 1.5rem 2rem;
        border-radius: 12px;
        color: white;
        margin-bottom: 1.5rem;
        box-shadow: 0 4px 12px rgba(0,0,0,0.15);
    }
    .main-header h1 {
        margin: 0;
        font-size: 1.8rem;
        font-weight: 700;
    }
    .main-header p {
        margin: 0.3rem 0 0 0;
        opacity: 0.9;
        font-size: 1rem;
    }

    /* Cards métriques */
    .metric-card {
        background: white;
        border-radius: 10px;
        padding: 1.2rem;
        box-shadow: 0 2px 8px rgba(0,0,0,0.08);
        border-left: 4px solid #2E7D32;
        transition: transform 0.2s;
    }
    .metric-card:hover {
        transform: translateY(-2px);
    }
    .metric-value {
        font-size: 2rem;
        font-weight: 700;
        color: #2E7D32;
    }
    .metric-label {
        font-size: 0.85rem;
        color: #666;
        text-transform: uppercase;
        letter-spacing: 0.5px;
    }

    /* Sidebar */
    [data-testid="stSidebar"] {
        background: linear-gradient(180deg, #E8F5E9 0%, #F5F5F5 100%);
    }
    [data-testid="stSidebar"] .stMarkdown h1 {
        color: #2E7D32;
    }

    /* Boutons */
    .stButton > button {
        background-color: #2E7D32;
        color: white;
        border: none;
        border-radius: 8px;
        padding: 0.5rem 1.5rem;
        font-weight: 600;
    }
    .stButton > button:hover {
        background-color: #1B5E20;
    }

    /* Status badges */
    .badge-pass { background: #E8F5E9; color: #2E7D32; padding: 4px 12px; border-radius: 20px; font-weight: 600; }
    .badge-warning { background: #FFF3E0; color: #E65100; padding: 4px 12px; border-radius: 20px; font-weight: 600; }
    .badge-fail { background: #FFEBEE; color: #C62828; padding: 4px 12px; border-radius: 20px; font-weight: 600; }

    /* Chat */
    .chat-message-user {
        background: #E3F2FD;
        padding: 1rem;
        border-radius: 12px 12px 4px 12px;
        margin: 0.5rem 0;
    }
    .chat-message-bot {
        background: #E8F5E9;
        padding: 1rem;
        border-radius: 12px 12px 12px 4px;
        margin: 0.5rem 0;
    }

    /* Footer */
    .footer {
        text-align: center;
        padding: 1rem;
        color: #999;
        font-size: 0.8rem;
        border-top: 1px solid #eee;
        margin-top: 2rem;
    }
</style>
""", unsafe_allow_html=True)


# ─────────────────────────── Initialisation ──────────────────────────────────
@st.cache_resource
def init_data():
    """Charge les données de démonstration une seule fois."""
    db_service.initialize()
    return True


init_data()

# ─────────────────────────── Sidebar ─────────────────────────────────────────
with st.sidebar:
    st.markdown("# 💊 PharmaHR")
    st.markdown("**Assistant RH Intelligent**")
    st.markdown("---")

    # Navigation
    page = st.radio(
        "Navigation",
        options=[
            "🏠 Tableau de bord",
            "💬 Chat IA",
            "📅 Planning",
            "🏖️ Absences & Congés",
            "✅ Conformité",
            "📊 Prévisions",
            "👥 Employés",
        ],
        label_visibility="collapsed",
    )

    st.markdown("---")

    # Info
    employees = db_service.get_all_employees()
    st.caption(f"👥 {len(employees)} employés chargés")
    st.caption("🔒 Mode démonstration")
    st.caption("v1.0.0 — Nuit de l'IA 2025")

# ─────────────────────────── Routage des pages ───────────────────────────────
if page == "🏠 Tableau de bord":
    from pages.dashboard import render
    render()
elif page == "💬 Chat IA":
    from pages.chat import render
    render()
elif page == "📅 Planning":
    from pages.planning import render
    render()
elif page == "🏖️ Absences & Congés":
    from pages.absences import render
    render()
elif page == "✅ Conformité":
    from pages.compliance_view import render
    render()
elif page == "📊 Prévisions":
    from pages.forecasting_view import render
    render()
elif page == "👥 Employés":
    from pages.employees import render
    render()

# ─────────────────────────── Footer ──────────────────────────────────────────
st.markdown(
    '<div class="footer">PharmaHR Agent v1.0.0 — Propulsé par IA | '
    'Nuit de l\'IA 2025 🏆</div>',
    unsafe_allow_html=True,
)
