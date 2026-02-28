"""
PharmaHR Agent — Page Employés.

Répertoire des employés avec fiches détaillées.
"""

from __future__ import annotations

import streamlit as st
import plotly.express as px
import pandas as pd
from datetime import date

from src.services.database_service import db_service


def render():
    """Rendu de la page Employés."""

    st.markdown("""
    <div class="main-header">
        <h1>👥 Répertoire des Employés</h1>
        <p>Fiches individuelles et gestion de l'équipe</p>
    </div>
    """, unsafe_allow_html=True)

    employees = db_service.get_all_employees()

    # ────────────────── Filtres ──────────────────────────
    col_search, col_role, col_contract = st.columns([2, 1, 1])

    with col_search:
        search = st.text_input("🔍 Rechercher", placeholder="Nom, prénom ou ID…")

    with col_role:
        roles = ["Tous"] + sorted(set(e.role.value for e in employees))
        selected_role = st.selectbox("Rôle", options=roles)

    with col_contract:
        contracts = ["Tous"] + sorted(set(e.contract_type.value for e in employees))
        selected_contract = st.selectbox("Contrat", options=contracts)

    # Filtrage
    filtered = employees
    if search:
        search_lower = search.lower()
        filtered = [
            e for e in filtered
            if search_lower in e.full_name.lower()
            or search_lower in e.id.lower()
        ]
    if selected_role != "Tous":
        filtered = [e for e in filtered if e.role.value == selected_role]
    if selected_contract != "Tous":
        filtered = [e for e in filtered if e.contract_type.value == selected_contract]

    st.caption(f"📋 {len(filtered)} employé(s) affiché(s) sur {len(employees)}")
    st.markdown("---")

    # ────────────────── Tableau synthétique ───────────────
    if filtered:
        rows = []
        for emp in filtered:
            rows.append({
                "ID": emp.id,
                "Nom complet": emp.full_name,
                "Rôle": emp.role.value.replace("_", " ").title(),
                "Contrat": emp.contract_type.value,
                "Heures/sem": emp.weekly_hours,
                "Email": emp.email or "—",
                "Pharmacien": "✅" if emp.is_pharmacist else "—",
                "Diplômes": len(emp.diplomas),
            })

        df = pd.DataFrame(rows)

        # Style
        st.dataframe(
            df,
            use_container_width=True,
            hide_index=True,
            column_config={
                "ID": st.column_config.TextColumn("ID", width="small"),
                "Heures/sem": st.column_config.NumberColumn("H/sem", format="%d"),
            },
        )

        # ────────────────── Fiches individuelles ─────────
        st.markdown("---")
        st.subheader("📋 Fiche employé détaillée")

        emp_options = {f"{e.full_name} ({e.id})": e.id for e in filtered}
        selected_emp_label = st.selectbox(
            "Sélectionner un employé",
            options=list(emp_options.keys()),
        )
        selected_emp_id = emp_options[selected_emp_label]
        emp = db_service.get_employee(selected_emp_id)

        if emp:
            col_info, col_details = st.columns([1, 1])

            with col_info:
                st.markdown(f"""
                <div class="metric-card" style="padding: 1.5rem;">
                    <h3 style="margin: 0; color: #2E7D32;">{emp.full_name}</h3>
                    <p style="color: #666; margin: 0.3rem 0;">
                        {emp.role.value.replace('_', ' ').title()} — {emp.contract_type.value}
                    </p>
                </div>
                """, unsafe_allow_html=True)

                st.markdown("<br>", unsafe_allow_html=True)
                st.markdown("**📧 Coordonnées**")
                st.markdown(f"  • Email : {emp.email or '—'}")
                st.markdown(f"  • Téléphone : {emp.phone or '—'}")
                if emp.hire_date:
                    tenure = (date.today() - emp.hire_date).days // 365
                    st.markdown(f"  • Embauché le : {emp.hire_date.strftime('%d/%m/%Y')} ({tenure} an(s))")
                st.markdown(f"  • Heures hebdo : {emp.weekly_hours}h")
                st.markdown(f"  • Pharmacien : {'✅ Oui' if emp.is_pharmacist else '❌ Non'}")

            with col_details:
                # Diplômes
                st.markdown("**🎓 Diplômes**")
                if emp.diplomas:
                    for d in emp.diplomas:
                        st.markdown(
                            f"  • **{d.name}** — {d.institution} "
                            f"({d.date_obtained.strftime('%Y')})"
                        )
                else:
                    st.caption("Aucun diplôme enregistré")

                # Certifications
                st.markdown("**📜 Certifications**")
                if emp.certifications:
                    for c in emp.certifications:
                        status = "❌ Expirée" if c.is_expired else "✅"
                        expiry = c.expiry_date.strftime("%d/%m/%Y") if c.expiry_date else "—"
                        dpc = "🏥 DPC" if c.dpc_compliant else ""
                        st.markdown(
                            f"  • {status} **{c.name}** — Expire : {expiry} {dpc}"
                        )
                else:
                    st.caption("Aucune certification enregistrée")

            # Solde de congés
            if emp.leave_balance:
                st.markdown("---")
                st.markdown("**🏖️ Solde de congés**")
                lb = emp.leave_balance
                c1, c2, c3, c4 = st.columns(4)
                c1.metric("CP Restants", f"{lb.conges_payes}j")
                c2.metric("RTT Restants", f"{lb.rtt}j")
                c3.metric("Maladie Pris", f"{lb.conges_maladie_pris}j")
                c4.metric("Formation", f"{lb.conges_formation}j")

                # Barre de progression CP
                if lb.conges_payes >= 0:
                    max_cp = 25.0  # Standard annual CP allocation
                    taken = max_cp - lb.conges_payes
                    usage_pct = taken / max_cp if max_cp > 0 else 0
                    st.progress(
                        min(max(usage_pct, 0.0), 1.0),
                        text=f"CP utilisés : {taken:.0f}/{max_cp:.0f}",
                    )

            # Disponibilités
            if emp.availability:
                st.markdown("---")
                st.markdown("**📅 Disponibilités hebdomadaires**")
                avail_data = []
                day_names = ["Lundi", "Mardi", "Mercredi", "Jeudi", "Vendredi", "Samedi"]
                for day_name, attr_name in zip(
                    day_names,
                    ["lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi"],
                ):
                    day = getattr(emp.availability, attr_name, None)
                    if day and day.available:
                        avail_data.append({
                            "Jour": day_name,
                            "Disponible": "✅",
                            "Début": day.start_time or "—",
                            "Fin": day.end_time or "—",
                        })
                    else:
                        avail_data.append({
                            "Jour": day_name,
                            "Disponible": "❌",
                            "Début": "—",
                            "Fin": "—",
                        })
                df_avail = pd.DataFrame(avail_data)
                st.dataframe(df_avail, use_container_width=True, hide_index=True)

    else:
        st.info("Aucun employé ne correspond aux critères de recherche.")
