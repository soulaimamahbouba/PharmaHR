"""
PharmaHR Agent — Page Chat IA.

Interface conversationnelle avec l'agent RH intelligent.
"""

from __future__ import annotations

import streamlit as st
from datetime import datetime
import asyncio

from src.agent.core import PharmaHRAgent


def render():
    """Rendu de la page Chat IA."""

    st.markdown("""
    <div class="main-header">
        <h1>💬 Chat IA — PharmaHR Agent</h1>
        <p>Posez vos questions RH en langage naturel</p>
    </div>
    """, unsafe_allow_html=True)

    # Initialiser l'agent et l'historique
    if "agent" not in st.session_state:
        st.session_state.agent = PharmaHRAgent()

    if "chat_history" not in st.session_state:
        st.session_state.chat_history = [
            {
                "role": "assistant",
                "content": (
                    "Bonjour ! 👋 Je suis **PharmaHR Agent**, votre assistant RH intelligent.\n\n"
                    "Je peux vous aider avec :\n"
                    "- 📅 **Planning** — Consulter ou optimiser les plannings\n"
                    "- 🏖️ **Congés** — Gérer les demandes de congé\n"
                    "- ✅ **Conformité** — Vérifier la conformité réglementaire\n"
                    "- 📊 **Prévisions** — Anticiper les besoins en personnel\n"
                    "- 👥 **Employés** — Consulter les fiches employés\n\n"
                    "Comment puis-je vous aider ?"
                ),
                "timestamp": datetime.now().strftime("%H:%M"),
            }
        ]

    # Suggestions rapides
    st.markdown("**💡 Suggestions :**")
    suggestions_cols = st.columns(4)
    suggestions = [
        "📅 Qui travaille aujourd'hui ?",
        "🏖️ Combien de jours de congé reste-t-il à Marie ?",
        "✅ Vérifie la conformité",
        "📊 Prévisions de la semaine",
    ]
    for i, suggestion in enumerate(suggestions):
        with suggestions_cols[i]:
            if st.button(suggestion, key=f"suggestion_{i}", use_container_width=True):
                st.session_state.pending_message = suggestion

    st.markdown("---")

    # Afficher l'historique
    chat_container = st.container()
    with chat_container:
        for msg in st.session_state.chat_history:
            if msg["role"] == "user":
                st.markdown(f"""
                <div class="chat-message-user">
                    <strong>🧑 Vous</strong> <span style="color: #999; font-size: 0.8rem;">
                    {msg.get('timestamp', '')}</span><br>
                    {msg['content']}
                </div>
                """, unsafe_allow_html=True)
            else:
                st.markdown(f"""
                <div class="chat-message-bot">
                    <strong>💊 PharmaHR</strong> <span style="color: #999; font-size: 0.8rem;">
                    {msg.get('timestamp', '')}</span><br>
                    {msg['content']}
                </div>
                """, unsafe_allow_html=True)

    # Champ de saisie
    user_input = st.chat_input("Tapez votre message ici…")

    # Gérer les messages en attente (via suggestions)
    if hasattr(st.session_state, "pending_message") and st.session_state.pending_message:
        user_input = st.session_state.pending_message
        st.session_state.pending_message = None

    if user_input:
        now = datetime.now().strftime("%H:%M")

        # Ajouter le message utilisateur
        st.session_state.chat_history.append({
            "role": "user",
            "content": user_input,
            "timestamp": now,
        })

        # Traiter le message
        with st.spinner("💭 PharmaHR réfléchit…"):
            try:
                try:
                    loop = asyncio.get_running_loop()
                except RuntimeError:
                    loop = None

                if loop and loop.is_running():
                    import concurrent.futures
                    with concurrent.futures.ThreadPoolExecutor() as pool:
                        result = pool.submit(
                            asyncio.run,
                            st.session_state.agent.process_message(user_input)
                        ).result()
                else:
                    result = asyncio.run(
                        st.session_state.agent.process_message(user_input)
                    )
                response = result.get("response", "Désolé, je n'ai pas compris votre demande.")
                intent = result.get("intent", "GENERAL")

                # Ajouter la réponse
                st.session_state.chat_history.append({
                    "role": "assistant",
                    "content": response,
                    "timestamp": datetime.now().strftime("%H:%M"),
                    "intent": intent,
                })

                # Suggestions de suivi
                follow_up = result.get("suggestions", [])
                if follow_up:
                    st.session_state.chat_history.append({
                        "role": "assistant",
                        "content": "**Suggestions :** " + " | ".join(follow_up),
                        "timestamp": "",
                    })

            except Exception as e:
                st.session_state.chat_history.append({
                    "role": "assistant",
                    "content": f"⚠️ Erreur lors du traitement : {str(e)}",
                    "timestamp": datetime.now().strftime("%H:%M"),
                })

        st.rerun()

    # Bouton effacer l'historique
    st.markdown("---")
    col_clear, col_export = st.columns([1, 1])
    with col_clear:
        if st.button("🗑️ Effacer la conversation", use_container_width=True):
            st.session_state.chat_history = st.session_state.chat_history[:1]
            st.rerun()
    with col_export:
        if st.button("📥 Exporter la conversation", use_container_width=True):
            export_text = "\n\n".join(
                f"[{m.get('timestamp', '')}] {'Vous' if m['role'] == 'user' else 'PharmaHR'}: {m['content']}"
                for m in st.session_state.chat_history
            )
            st.download_button(
                "💾 Télécharger",
                data=export_text,
                file_name=f"pharma_hr_chat_{datetime.now().strftime('%Y%m%d_%H%M')}.txt",
                mime="text/plain",
            )
