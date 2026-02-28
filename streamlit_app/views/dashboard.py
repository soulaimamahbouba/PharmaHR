"""
PharmaHR Agent — Page Tableau de bord.

Vue d'ensemble avec KPIs, alertes et graphiques.
"""

from __future__ import annotations

import streamlit as st
import plotly.express as px
import plotly.graph_objects as go
import pandas as pd
from datetime import date, datetime, timedelta

from src.services.database_service import db_service
from src.modules.compliance import ComplianceModule
from src.modules.forecasting import ForecastingModule


def render():
    """Rendu de la page Tableau de bord."""

    # Header
    st.markdown("""
    <div class="main-header">
        <h1>🏠 Tableau de Bord</h1>
        <p>Vue d'ensemble de votre pharmacie — Mise à jour en temps réel</p>
    </div>
    """, unsafe_allow_html=True)

    # ────────────────────── KPIs ──────────────────────────
    employees = db_service.get_all_employees()
    leaves = db_service.get_all_leave_requests()
    today = date.today()

    pharmacists = [e for e in employees if e.is_pharmacist]
    pending_leaves = [lr for lr in leaves if lr.status.value == "pending"]
    active_leaves = [
        lr for lr in leaves
        if lr.status.value == "approved" and lr.start_date <= today <= lr.end_date
    ]

    col1, col2, col3, col4 = st.columns(4)

    with col1:
        st.markdown("""
        <div class="metric-card">
            <div class="metric-value">{}</div>
            <div class="metric-label">Employés actifs</div>
        </div>
        """.format(len(employees)), unsafe_allow_html=True)

    with col2:
        st.markdown("""
        <div class="metric-card">
            <div class="metric-value">{}</div>
            <div class="metric-label">Pharmaciens</div>
        </div>
        """.format(len(pharmacists)), unsafe_allow_html=True)

    with col3:
        st.markdown("""
        <div class="metric-card" style="border-left-color: #FF9800;">
            <div class="metric-value" style="color: #FF9800;">{}</div>
            <div class="metric-label">Demandes en attente</div>
        </div>
        """.format(len(pending_leaves)), unsafe_allow_html=True)

    with col4:
        st.markdown("""
        <div class="metric-card" style="border-left-color: #1565C0;">
            <div class="metric-value" style="color: #1565C0;">{}</div>
            <div class="metric-label">Absents aujourd'hui</div>
        </div>
        """.format(len(active_leaves)), unsafe_allow_html=True)

    st.markdown("<br>", unsafe_allow_html=True)

    # ────────────────────── Graphiques ──────────────────────
    col_left, col_right = st.columns(2)

    with col_left:
        st.subheader("📊 Répartition par rôle")
        role_counts = {}
        for emp in employees:
            label = emp.role.value.replace("_", " ").title()
            role_counts[label] = role_counts.get(label, 0) + 1

        fig_roles = px.pie(
            names=list(role_counts.keys()),
            values=list(role_counts.values()),
            color_discrete_sequence=["#2E7D32", "#4CAF50", "#81C784", "#1565C0", "#90CAF9"],
            hole=0.4,
        )
        fig_roles.update_layout(
            margin=dict(t=20, b=20, l=20, r=20),
            height=300,
            showlegend=True,
            legend=dict(orientation="h", y=-0.15),
        )
        st.plotly_chart(fig_roles, use_container_width=True)

    with col_right:
        st.subheader("📈 Prévision d'activité (7 jours)")
        fm = ForecastingModule()
        forecast = fm.generate_forecast(today, days=7)

        days_labels = [f["day_name"][:3] for f in forecast["daily_forecasts"]]
        staff_needed = [f["staff_needed"] for f in forecast["daily_forecasts"]]
        coefficients = [f["coefficient"] for f in forecast["daily_forecasts"]]

        fig_forecast = go.Figure()
        fig_forecast.add_trace(go.Bar(
            x=days_labels,
            y=staff_needed,
            name="Effectif nécessaire",
            marker_color="#2E7D32",
        ))
        fig_forecast.add_trace(go.Scatter(
            x=days_labels,
            y=coefficients,
            name="Coefficient activité",
            yaxis="y2",
            line=dict(color="#1565C0", width=3),
            mode="lines+markers",
        ))
        fig_forecast.update_layout(
            yaxis=dict(title="Effectif", side="left"),
            yaxis2=dict(title="Coefficient", side="right", overlaying="y"),
            height=300,
            margin=dict(t=20, b=20),
            legend=dict(orientation="h", y=-0.15),
            bargap=0.3,
        )
        st.plotly_chart(fig_forecast, use_container_width=True)

    # ────────────────────── Alertes & Conformité ──────────
    st.subheader("🔔 Alertes & Notifications")

    col_alerts, col_compliance = st.columns(2)

    with col_alerts:
        # Demandes en attente
        if pending_leaves:
            for lr in pending_leaves[:3]:
                st.warning(
                    f"📋 **{lr.employee_name}** — Demande de {lr.leave_type.value} "
                    f"du {lr.start_date.strftime('%d/%m')} au {lr.end_date.strftime('%d/%m')} "
                    f"en attente de validation."
                )
        else:
            st.success("✅ Aucune demande en attente")

        # Certifications expirant bientôt
        for emp in employees:
            for cert in emp.expiring_certifications:
                st.warning(
                    f"📜 **{emp.full_name}** — Certification \"{cert.name}\" "
                    f"expire dans {cert.days_until_expiry} jours."
                )

    with col_compliance:
        st.markdown("**Score de conformité rapide**")
        try:
            cm = ComplianceModule()
            report = cm.run_full_check()
            score = report.overall_score

            color = "#2E7D32" if score >= 80 else "#FF9800" if score >= 60 else "#C62828"
            st.markdown(f"""
            <div style="text-align: center; padding: 1rem;">
                <div style="font-size: 3rem; font-weight: 700; color: {color};">
                    {score:.0f}/100
                </div>
                <div style="color: #666;">Score de conformité global</div>
            </div>
            """, unsafe_allow_html=True)

            st.markdown(
                f"✅ {len(report.passed_checks)} conforme(s) | "
                f"⚠️ {report.warnings} avertissement(s) | "
                f"❌ {report.critical_issues} critique(s)"
            )
        except Exception as e:
            st.info(f"Score de conformité indisponible : {e}")

    # ────────────────────── Présences du jour ────────────
    st.subheader(f"📅 Présences — {today.strftime('%A %d %B %Y').capitalize()}")

    schedules_today = db_service.get_schedules_for_date(today)
    if schedules_today:
        df = pd.DataFrame([
            {
                "Employé": s.employee_name,
                "Rôle": s.role_during_shift.value.replace("_", " ").title() if s.role_during_shift else "—",
                "Début": s.start_time,
                "Fin": s.end_time,
                "Durée (h)": f"{s.duration_hours:.1f}",
            }
            for s in schedules_today
        ])
        st.dataframe(df, use_container_width=True, hide_index=True)
    else:
        st.info("Aucun planning trouvé pour aujourd'hui. Consultez les données de démonstration dans l'onglet Planning.")
