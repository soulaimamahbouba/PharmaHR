"""
PharmaHR Agent — Page Conformité.

Tableau de bord de conformité réglementaire.
"""

from __future__ import annotations

import streamlit as st
import plotly.express as px
import plotly.graph_objects as go
import pandas as pd
from datetime import datetime

from src.modules.compliance import ComplianceModule


def render():
    """Rendu de la page Conformité."""

    st.markdown("""
    <div class="main-header">
        <h1>✅ Conformité Réglementaire</h1>
        <p>Audit automatisé — Code du travail & Code de la santé publique</p>
    </div>
    """, unsafe_allow_html=True)

    compliance = ComplianceModule()

    # Bouton d'audit
    if st.button("🔍 Lancer un audit complet", use_container_width=True, type="primary"):
        st.session_state.compliance_report = None  # Force re-run

    # Exécuter l'audit
    with st.spinner("🔍 Audit de conformité en cours…"):
        report = compliance.run_full_check()

    # ────────────────── Score global ─────────────────────
    score = report.overall_score
    if score >= 80:
        score_color = "#2E7D32"
        score_label = "CONFORME"
        score_emoji = "✅"
    elif score >= 60:
        score_color = "#FF9800"
        score_label = "ATTENTION REQUISE"
        score_emoji = "⚠️"
    else:
        score_color = "#C62828"
        score_label = "NON CONFORME"
        score_emoji = "❌"

    col_score, col_stats = st.columns([1, 2])

    with col_score:
        # Jauge de score
        fig_gauge = go.Figure(go.Indicator(
            mode="gauge+number",
            value=score,
            title={"text": "Score de Conformité"},
            gauge={
                "axis": {"range": [0, 100]},
                "bar": {"color": score_color},
                "steps": [
                    {"range": [0, 40], "color": "#FFCDD2"},
                    {"range": [40, 70], "color": "#FFF9C4"},
                    {"range": [70, 100], "color": "#C8E6C9"},
                ],
                "threshold": {
                    "line": {"color": "black", "width": 3},
                    "thickness": 0.8,
                    "value": score,
                },
            },
        ))
        fig_gauge.update_layout(height=280, margin=dict(t=50, b=10))
        st.plotly_chart(fig_gauge, use_container_width=True)

    with col_stats:
        st.markdown(f"""
        <div style="padding: 1rem;">
            <h2 style="color: {score_color};">{score_emoji} {score_label}</h2>
            <p style="font-size: 1.1rem;">
                Dernier audit : {datetime.now().strftime('%d/%m/%Y à %H:%M')}
            </p>
        </div>
        """, unsafe_allow_html=True)

        c1, c2, c3 = st.columns(3)
        c1.metric("✅ Conformes", len(report.passed_checks))
        c2.metric("⚠️ Avertissements", report.warnings)
        c3.metric("❌ Critiques", report.critical_issues)

    st.markdown("---")

    # ────────────────── Détails des vérifications ────────
    tab_all, tab_critical, tab_warn, tab_pass = st.tabs([
        "📋 Toutes", "❌ Critiques", "⚠️ Avertissements", "✅ Conformes"
    ])

    def render_checks(checks: list):
        if not checks:
            st.info("Aucun élément dans cette catégorie.")
            return

        for check in checks:
            status_map = {
                "pass": ("✅", "success"),
                "fail": ("❌", "error"),
                "warning": ("⚠️", "warning"),
            }
            icon, alert_type = status_map.get(check.status.value, ("ℹ️", "info"))

            with st.expander(f"{icon} {check.check_type.value}", expanded=check.status.value == "fail"):
                st.markdown(check.details)

                if check.regulation_reference:
                    st.caption(f"📖 Référence : {check.regulation_reference}")

                if check.remediation_actions:
                    st.markdown("**Actions correctives :**")
                    for action in check.remediation_actions:
                        st.markdown(f"  → {action}")

                if check.affected_employees:
                    st.caption(f"👤 Employé(s) concerné(s) : {', '.join(check.affected_employees)}")

    with tab_all:
        render_checks(report.checks)

    with tab_critical:
        render_checks(report.failed_checks)

    with tab_warn:
        render_checks(report.warning_checks)

    with tab_pass:
        render_checks(report.passed_checks)

    # ────────────────── Répartition par catégorie ────────
    st.subheader("📊 Répartition par type de vérification")

    type_stats = {}
    for check in report.checks:
        ct = check.check_type.value
        if ct not in type_stats:
            type_stats[ct] = {"pass": 0, "fail": 0, "warning": 0}
        type_stats[ct][check.status.value] += 1

    if type_stats:
        categories = list(type_stats.keys())
        passes = [type_stats[c]["pass"] for c in categories]
        warnings = [type_stats[c]["warning"] for c in categories]
        fails = [type_stats[c]["fail"] for c in categories]

        fig_bar = go.Figure()
        fig_bar.add_trace(go.Bar(name="✅ Conforme", x=categories, y=passes, marker_color="#4CAF50"))
        fig_bar.add_trace(go.Bar(name="⚠️ Avertissement", x=categories, y=warnings, marker_color="#FF9800"))
        fig_bar.add_trace(go.Bar(name="❌ Non conforme", x=categories, y=fails, marker_color="#F44336"))

        fig_bar.update_layout(
            barmode="stack",
            height=350,
            margin=dict(t=20, b=30),
            legend=dict(orientation="h", y=-0.15),
        )
        st.plotly_chart(fig_bar, use_container_width=True)

    # ────────────────── Résumé textuel ───────────────────
    if report.summary:
        st.subheader("📝 Résumé du rapport")
        st.markdown(report.summary)
