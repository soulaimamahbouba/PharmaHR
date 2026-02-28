"""
PharmaHR Agent — Page Prévisions.

Prévisions d'activité et besoins en personnel.
"""

from __future__ import annotations

import streamlit as st
import plotly.express as px
import plotly.graph_objects as go
import pandas as pd
from datetime import date, timedelta

from src.modules.forecasting import ForecastingModule, SEASONAL_COEFFICIENTS


def render():
    """Rendu de la page Prévisions."""

    st.markdown("""
    <div class="main-header">
        <h1>📊 Prévisions & Tendances</h1>
        <p>Anticipez les besoins en personnel grâce à l'IA</p>
    </div>
    """, unsafe_allow_html=True)

    forecasting = ForecastingModule()

    tab_weekly, tab_monthly, tab_seasonal = st.tabs([
        "📅 Prévision hebdomadaire", "📆 Outlook mensuel", "🌡️ Saisonnalité"
    ])

    # ────────────────── Tab : Prévision hebdomadaire ─────
    with tab_weekly:
        col_date, col_days = st.columns([2, 1])
        with col_date:
            start_date = st.date_input(
                "Date de début",
                value=date.today(),
                format="DD/MM/YYYY",
                key="forecast_start",
            )
        with col_days:
            num_days = st.slider("Nombre de jours", min_value=3, max_value=30, value=7)

        forecast = forecasting.generate_forecast(start_date, num_days)

        # KPIs
        summary = forecast["summary"]
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("👥 Moy. effectif", f"{summary['avg_staff_needed']:.1f}")
        c2.metric("⏱️ Heures totales", f"{summary['total_hours_needed']:.0f}h")
        c3.metric("📈 Jour pic", summary["peak_day"])
        c4.metric("📉 Jour creux", summary["low_day"])

        # Graphique effectifs
        st.subheader("📈 Effectifs nécessaires")
        daily = forecast["daily_forecasts"]
        df_daily = pd.DataFrame(daily)

        fig = go.Figure()
        fig.add_trace(go.Bar(
            x=df_daily["day_name"],
            y=df_daily["staff_needed"],
            name="Effectif total",
            marker_color="#2E7D32",
        ))
        fig.add_trace(go.Bar(
            x=df_daily["day_name"],
            y=df_daily["pharmacists_needed"],
            name="Pharmaciens",
            marker_color="#1565C0",
        ))
        fig.add_trace(go.Scatter(
            x=df_daily["day_name"],
            y=df_daily["coefficient"],
            name="Coefficient activité",
            yaxis="y2",
            line=dict(color="#FF9800", width=3, dash="dot"),
            mode="lines+markers",
        ))

        fig.update_layout(
            yaxis=dict(title="Nombre d'employés"),
            yaxis2=dict(title="Coefficient", overlaying="y", side="right"),
            height=400,
            barmode="group",
            legend=dict(orientation="h", y=-0.15),
            margin=dict(t=20, b=30),
        )
        st.plotly_chart(fig, use_container_width=True)

        # Alertes
        alerts = []
        for day in daily:
            alerts.extend(day.get("alerts", []))
        if alerts:
            st.subheader("🔔 Alertes")
            for alert in alerts:
                st.warning(alert)

        # Impact des absences
        leave_impact = forecast.get("leave_impact", {})
        if leave_impact.get("total_absent_days", 0) > 0:
            st.subheader("🏖️ Impact des absences")
            risk = leave_impact["staffing_risk"]
            risk_color = {"élevé": "🔴", "modéré": "🟡", "faible": "🟢"}.get(risk, "⚪")
            st.markdown(
                f"**Risque de sous-effectif : {risk_color} {risk.upper()}**\n\n"
                f"- {leave_impact['total_absent_days']} jours d'absence prévus\n"
                f"- {leave_impact['pharmacist_absent_days']} jours d'absence pharmacien"
            )

        # Recommandations
        recs = forecast.get("recommendations", [])
        if recs:
            st.subheader("💡 Recommandations")
            for rec in recs:
                st.markdown(rec)

    # ────────────────── Tab : Outlook mensuel ────────────
    with tab_monthly:
        col_m, col_y = st.columns(2)
        with col_m:
            month = st.selectbox(
                "Mois",
                options=list(range(1, 13)),
                format_func=lambda m: ForecastingModule._month_name_fr(m),
                index=date.today().month - 1,
            )
        with col_y:
            year = st.number_input("Année", min_value=2024, max_value=2030, value=date.today().year)

        outlook = forecasting.get_monthly_outlook(month, year)

        # KPIs
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("📅 Jours ouvrés", outlook["working_days"])
        c2.metric("📊 Coefficient", f"{outlook['seasonal_coefficient']:.2f}")
        c3.metric("⏱️ Heures estimées", f"{outlook['estimated_total_hours']:.0f}h")
        c4.metric("👥 ETP nécessaires", f"{outlook['estimated_etp_needed']:.1f}")

        # Tendance
        trend_map = {"hausse": "📈 En hausse", "baisse": "📉 En baisse", "stable": "➡️ Stable"}
        st.info(f"**Tendance d'activité : {trend_map.get(outlook['activity_trend'], '—')}**")

        # Événements clés
        st.subheader("🎯 Événements clés du mois")
        for event in outlook.get("key_events", []):
            st.markdown(f"  • {event}")

    # ────────────────── Tab : Saisonnalité ───────────────
    with tab_seasonal:
        st.subheader("🌡️ Courbe de saisonnalité annuelle")

        months_fr = [ForecastingModule._month_name_fr(m) for m in range(1, 13)]
        coeffs = [SEASONAL_COEFFICIENTS[m] for m in range(1, 13)]

        fig_season = go.Figure()
        fig_season.add_trace(go.Scatter(
            x=months_fr,
            y=coeffs,
            mode="lines+markers+text",
            text=[f"{c:.2f}" for c in coeffs],
            textposition="top center",
            line=dict(color="#2E7D32", width=3),
            fill="tozeroy",
            fillcolor="rgba(46, 125, 50, 0.1)",
            marker=dict(size=10),
        ))
        fig_season.add_hline(
            y=1.0,
            line_dash="dash",
            line_color="gray",
            annotation_text="Activité normale",
        )
        fig_season.update_layout(
            yaxis=dict(title="Coefficient d'activité", range=[0.5, 1.5]),
            xaxis=dict(title=""),
            height=400,
            margin=dict(t=20, b=30),
        )
        st.plotly_chart(fig_season, use_container_width=True)

        # Périodes clés
        st.subheader("📋 Périodes clés à anticiper")

        col_high, col_low = st.columns(2)
        with col_high:
            st.markdown("**📈 Pics d'activité**")
            high_months = [
                (m, SEASONAL_COEFFICIENTS[m])
                for m in range(1, 13)
                if SEASONAL_COEFFICIENTS[m] > 1.1
            ]
            for m, c in sorted(high_months, key=lambda x: -x[1]):
                st.markdown(
                    f"  • **{ForecastingModule._month_name_fr(m)}** — "
                    f"Coefficient {c:.2f}"
                )

        with col_low:
            st.markdown("**📉 Creux d'activité**")
            low_months = [
                (m, SEASONAL_COEFFICIENTS[m])
                for m in range(1, 13)
                if SEASONAL_COEFFICIENTS[m] < 0.95
            ]
            for m, c in sorted(low_months, key=lambda x: x[1]):
                st.markdown(
                    f"  • **{ForecastingModule._month_name_fr(m)}** — "
                    f"Coefficient {c:.2f}"
                )
