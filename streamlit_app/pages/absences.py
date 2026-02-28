"""
PharmaHR Agent — Page Absences & Congés.

Gestion des demandes de congé, soldes et calendrier des absences.
"""

from __future__ import annotations

import streamlit as st
import plotly.express as px
import plotly.graph_objects as go
import pandas as pd
from datetime import date, datetime, timedelta

from src.services.database_service import db_service
from src.modules.leave_management import LeaveManagementModule
from src.models.leave import LeaveRequest, LeaveType, LeaveStatus


def render():
    """Rendu de la page Absences & Congés."""

    st.markdown("""
    <div class="main-header">
        <h1>🏖️ Absences & Congés</h1>
        <p>Gestion intelligente des demandes de congé</p>
    </div>
    """, unsafe_allow_html=True)

    tab_overview, tab_request, tab_calendar = st.tabs([
        "📋 Vue d'ensemble", "➕ Nouvelle demande", "📅 Calendrier"
    ])

    leave_module = LeaveManagementModule()

    # ────────────────── Tab : Vue d'ensemble ─────────────
    with tab_overview:
        leaves = db_service.get_all_leave_requests()

        # KPIs
        pending = [lr for lr in leaves if lr.status.value == "pending"]
        approved = [lr for lr in leaves if lr.status.value == "approved"]
        rejected = [lr for lr in leaves if lr.status.value == "rejected"]

        c1, c2, c3, c4 = st.columns(4)
        c1.metric("📨 Total", len(leaves))
        c2.metric("⏳ En attente", len(pending))
        c3.metric("✅ Approuvées", len(approved))
        c4.metric("❌ Refusées", len(rejected))

        st.markdown("---")

        # Tableau des demandes
        st.subheader("📋 Demandes de congé")
        if leaves:
            rows = []
            for lr in sorted(leaves, key=lambda x: x.created_at, reverse=True):
                status_badge = {
                    "pending": "⏳ En attente",
                    "approved": "✅ Approuvée",
                    "rejected": "❌ Refusée",
                    "cancelled": "🚫 Annulée",
                }.get(lr.status.value, lr.status.value)

                rows.append({
                    "ID": lr.id[:8],
                    "Employé": lr.employee_name,
                    "Type": lr.leave_type.value,
                    "Du": lr.start_date.strftime("%d/%m/%Y"),
                    "Au": lr.end_date.strftime("%d/%m/%Y"),
                    "Jours": lr.duration_days,
                    "Statut": status_badge,
                    "Motif": lr.reason[:40] + "…" if len(lr.reason) > 40 else lr.reason,
                })

            df = pd.DataFrame(rows)
            st.dataframe(df, use_container_width=True, hide_index=True)
        else:
            st.info("Aucune demande de congé enregistrée.")

        # Répartition par type
        if leaves:
            st.subheader("📊 Répartition par type")
            type_counts = {}
            for lr in leaves:
                label = lr.leave_type.value
                type_counts[label] = type_counts.get(label, 0) + 1

            fig = px.bar(
                x=list(type_counts.keys()),
                y=list(type_counts.values()),
                color=list(type_counts.keys()),
                color_discrete_sequence=["#2E7D32", "#4CAF50", "#81C784", "#1565C0",
                                         "#42A5F5", "#FF9800", "#FF5722", "#9C27B0"],
                labels={"x": "Type de congé", "y": "Nombre"},
            )
            fig.update_layout(
                height=300,
                margin=dict(t=10, b=30),
                showlegend=False,
            )
            st.plotly_chart(fig, use_container_width=True)

    # ────────────────── Tab : Nouvelle demande ───────────
    with tab_request:
        st.subheader("➕ Soumettre une demande de congé")

        employees = db_service.get_all_employees()

        with st.form("leave_form"):
            col1, col2 = st.columns(2)

            with col1:
                emp_options = {f"{e.full_name} ({e.id})": e.id for e in employees}
                selected_emp = st.selectbox(
                    "Employé",
                    options=list(emp_options.keys()),
                )
                employee_id = emp_options[selected_emp]

                leave_type = st.selectbox(
                    "Type de congé",
                    options=[lt.value for lt in LeaveType],
                )

                reason = st.text_area("Motif (optionnel)", max_chars=500)

            with col2:
                start_date = st.date_input("Date de début", value=date.today() + timedelta(days=7))
                end_date = st.date_input("Date de fin", value=date.today() + timedelta(days=10))
                medical_cert = st.checkbox("Certificat médical fourni")

            submitted = st.form_submit_button(
                "📤 Soumettre la demande",
                use_container_width=True,
                type="primary",
            )

        if submitted:
            if end_date < start_date:
                st.error("❌ La date de fin doit être postérieure à la date de début.")
            else:
                emp = db_service.get_employee(employee_id)
                leave_req = LeaveRequest(
                    employee_id=employee_id,
                    employee_name=emp.full_name if emp else employee_id,
                    leave_type=LeaveType(leave_type),
                    start_date=start_date,
                    end_date=end_date,
                    reason=reason,
                    medical_certificate=medical_cert,
                )

                with st.spinner("🤖 Analyse par l'agent IA…"):
                    result = leave_module.process_leave_request(leave_req)

                # Résultat
                decision = result.get("decision", {})
                approved_flag = decision.get("approved", False)
                score = decision.get("score", 0)

                if approved_flag:
                    st.success(
                        f"✅ **Demande approuvée** — Score de décision : {score:.0f}/100\n\n"
                        f"{decision.get('explanation', '')}"
                    )
                else:
                    st.error(
                        f"❌ **Demande refusée** — Score de décision : {score:.0f}/100\n\n"
                        f"{decision.get('explanation', '')}"
                    )

                # Détails du moteur de décision
                with st.expander("🔍 Détails de la décision (Transparence IA)"):
                    criteria = decision.get("criteria_details", {})
                    if criteria:
                        for criterion, details in criteria.items():
                            criterion_score = details.get("score", 0)
                            weight = details.get("weight", 0)
                            st.markdown(
                                f"**{criterion}** — Score : {criterion_score:.0f}/100 "
                                f"(Poids : {weight * 100:.0f}%)"
                            )
                            st.progress(criterion_score / 100)

    # ────────────────── Tab : Calendrier ─────────────────
    with tab_calendar:
        st.subheader("📅 Calendrier des absences")

        employees = db_service.get_all_employees()
        leaves = db_service.get_all_leave_requests()

        # Filtrer les congés approuvés
        approved_leaves = [lr for lr in leaves if lr.status.value == "approved"]

        if approved_leaves:
            # Gantt chart des absences
            gantt_data = []
            for lr in approved_leaves:
                gantt_data.append({
                    "Employé": lr.employee_name,
                    "Début": lr.start_date.isoformat(),
                    "Fin": lr.end_date.isoformat(),
                    "Type": lr.leave_type.value,
                })

            df_gantt = pd.DataFrame(gantt_data)
            df_gantt["Début"] = pd.to_datetime(df_gantt["Début"])
            df_gantt["Fin"] = pd.to_datetime(df_gantt["Fin"])

            fig = px.timeline(
                df_gantt,
                x_start="Début",
                x_end="Fin",
                y="Employé",
                color="Type",
                color_discrete_sequence=["#2E7D32", "#4CAF50", "#1565C0", "#FF9800"],
                title="Absences approuvées",
            )
            fig.update_layout(
                height=max(300, len(gantt_data) * 50),
                margin=dict(t=40, b=20),
            )
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("Aucune absence approuvée à afficher.")

        # Soldes de congés
        st.subheader("💰 Soldes de congés")
        balance_data = []
        for emp in employees:
            if emp.leave_balance:
                balance_data.append({
                    "Employé": emp.full_name,
                    "CP Acquis": emp.leave_balance.annual_leave_acquired,
                    "CP Pris": emp.leave_balance.annual_leave_taken,
                    "CP Restants": emp.leave_balance.annual_leave_remaining,
                    "RTT Acquis": emp.leave_balance.rtt_acquired,
                    "RTT Pris": emp.leave_balance.rtt_taken,
                    "RTT Restants": emp.leave_balance.rtt_remaining,
                })

        if balance_data:
            df_balance = pd.DataFrame(balance_data)
            st.dataframe(df_balance, use_container_width=True, hide_index=True)
        else:
            st.info("Aucun solde de congé disponible.")
