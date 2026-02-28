"""
PharmaHR Agent — Page Planning.

Visualisation et gestion des plannings hebdomadaires.
"""

from __future__ import annotations

import streamlit as st
import plotly.figure_factory as ff
import plotly.graph_objects as go
import pandas as pd
from datetime import date, datetime, timedelta

from src.services.database_service import db_service
from src.modules.scheduling import SchedulingModule


def render():
    """Rendu de la page Planning."""

    st.markdown("""
    <div class="main-header">
        <h1>📅 Planning Hebdomadaire</h1>
        <p>Visualisation et optimisation des plannings de l'équipe</p>
    </div>
    """, unsafe_allow_html=True)

    scheduling = SchedulingModule()

    # ────────────────── Sélection de semaine ─────────────
    col_date, col_action = st.columns([2, 1])
    with col_date:
        selected_date = st.date_input(
            "Semaine du",
            value=date(2026, 2, 23),  # Date des données de démo
            format="DD/MM/YYYY",
        )
        # Trouver le lundi de la semaine
        week_start = selected_date - timedelta(days=selected_date.weekday())
        week_end = week_start + timedelta(days=5)  # Samedi
        st.caption(
            f"Semaine du {week_start.strftime('%d/%m/%Y')} "
            f"au {week_end.strftime('%d/%m/%Y')}"
        )

    with col_action:
        st.markdown("<br>", unsafe_allow_html=True)
        optimize = st.button("🔄 Optimiser le planning", use_container_width=True)

    # ────────────────── Vue Gantt / Calendrier ────────────
    st.subheader("📊 Planning visuel")

    days = ["Lundi", "Mardi", "Mercredi", "Jeudi", "Vendredi", "Samedi"]
    schedules = db_service.get_all_schedules()

    # Filtrer par semaine
    week_shifts = [
        s for s in schedules
        if week_start <= s.date <= week_end
    ]

    if week_shifts:
        # Tableau croisé employé × jour
        pivot_data = {}
        for shift in week_shifts:
            name = shift.employee_name
            day_idx = shift.date.weekday()
            if day_idx < 6:
                day_name = days[day_idx]
                if name not in pivot_data:
                    pivot_data[name] = {d: "" for d in days}
                pivot_data[name][day_name] = (
                    f"{shift.start_time}-{shift.end_time}"
                )

        if pivot_data:
            df_pivot = pd.DataFrame.from_dict(pivot_data, orient="index")
            df_pivot = df_pivot[days]
            df_pivot.index.name = "Employé"

            # Style du tableau
            def color_cell(val):
                if val and val != "":
                    return "background-color: #E8F5E9; color: #2E7D32; font-weight: 600;"
                return "color: #CCC;"

            styled = df_pivot.style.map(color_cell)
            st.dataframe(styled, use_container_width=True, height=400)

        # Graphique timeline par jour
        st.subheader("⏰ Timeline quotidienne")
        selected_day = st.selectbox(
            "Jour",
            options=days,
            index=0,
        )
        day_idx = days.index(selected_day)
        target_day = week_start + timedelta(days=day_idx)

        day_shifts = db_service.get_schedules_for_date(target_day)
        if day_shifts:
            # Créer un Gantt simplifié
            gantt_data = []
            role_colors = {
                "pharmacien_titulaire": "#1B5E20",
                "pharmacien_adjoint": "#2E7D32",
                "préparateur": "#4CAF50",
                "étudiant": "#81C784",
                "rayonniste": "#1565C0",
            }
            for s in day_shifts:
                start_h, start_m = s.start_time.hour, s.start_time.minute
                end_h, end_m = s.end_time.hour, s.end_time.minute
                role_val = s.role_during_shift.value if s.role_during_shift else "autre"
                gantt_data.append({
                    "Employé": s.employee_name,
                    "Début": start_h + start_m / 60,
                    "Fin": end_h + end_m / 60,
                    "Rôle": role_val.replace("_", " ").title(),
                    "Color": role_colors.get(role_val, "#999"),
                })

            fig = go.Figure()
            for item in gantt_data:
                fig.add_trace(go.Bar(
                    y=[item["Employé"]],
                    x=[item["Fin"] - item["Début"]],
                    base=[item["Début"]],
                    orientation="h",
                    name=item["Rôle"],
                    marker_color=item["Color"],
                    text=f"{item['Début']:.0f}h-{item['Fin']:.0f}h ({item['Rôle']})",
                    textposition="inside",
                    showlegend=False,
                    hovertemplate=(
                        f"<b>{item['Employé']}</b><br>"
                        f"Rôle: {item['Rôle']}<br>"
                        f"Horaires: {item['Début']:.0f}h - {item['Fin']:.0f}h<br>"
                        f"Durée: {item['Fin'] - item['Début']:.1f}h"
                        "<extra></extra>"
                    ),
                ))

            fig.update_layout(
                xaxis=dict(
                    title="Heures",
                    range=[7, 21],
                    dtick=1,
                    ticksuffix="h",
                ),
                yaxis=dict(autorange="reversed"),
                height=max(250, len(gantt_data) * 45),
                margin=dict(l=10, r=10, t=10, b=30),
                barmode="stack",
            )
            st.plotly_chart(fig, use_container_width=True)

            # Résumé du jour
            pharmacists = [s for s in day_shifts if s.role_during_shift and s.role_during_shift.value.startswith("pharmacien")]
            total_hours = sum(s.duration_hours for s in day_shifts)
            st.info(
                f"**{selected_day} {target_day.strftime('%d/%m')}** — "
                f"{len(day_shifts)} employés | "
                f"{len(pharmacists)} pharmacien(s) | "
                f"{total_hours:.0f}h cumulées"
            )
        else:
            st.info(f"Aucun créneau planifié le {selected_day} {target_day.strftime('%d/%m/%Y')}.")

    else:
        st.info(
            "Aucun planning trouvé pour cette semaine. "
            "Les données de démo couvrent la semaine du 23/02/2026."
        )

    # ────────────────── Conflits ──────────────────────────
    st.subheader("⚠️ Détection de conflits")
    conflicts = scheduling.detect_conflicts(week_start)
    if conflicts:
        for c in conflicts:
            severity_icon = "🔴" if c.severity == "high" else "🟡" if c.severity == "medium" else "🟢"
            st.warning(f"{severity_icon} **{c.conflict_type}** — {c.description}")
    else:
        st.success("✅ Aucun conflit détecté pour cette semaine.")

    # ────────────────── Optimisation ──────────────────────
    if optimize:
        st.subheader("🔄 Planning optimisé")
        with st.spinner("Optimisation en cours…"):
            optimized = scheduling.generate_optimized_schedule(week_start)
            if optimized:
                st.success(f"✅ Planning optimisé généré — {len(optimized)} créneaux")
                opt_df = pd.DataFrame([
                    {
                        "Employé": s.employee_name,
                        "Date": s.date.strftime("%d/%m"),
                        "Début": s.start_time,
                        "Fin": s.end_time,
                        "Rôle": s.role_during_shift.value.replace("_", " ").title() if s.role_during_shift else "—",
                    }
                    for s in optimized
                ])
                st.dataframe(opt_df, use_container_width=True, hide_index=True)
            else:
                st.warning("Impossible de générer un planning optimisé avec les données disponibles.")
