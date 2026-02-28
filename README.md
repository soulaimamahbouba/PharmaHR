# 🏥 PharmaHR Agent — Assistant RH Intelligent pour Pharmacies

[![Python 3.11+](https://img.shields.io/badge/Python-3.11+-blue.svg)](https://python.org)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.104+-green.svg)](https://fastapi.tiangolo.com)
[![Streamlit](https://img.shields.io/badge/Streamlit-1.29+-red.svg)](https://streamlit.io)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

> Un agent IA conversationnel et décisionnel dédié à la gestion des ressources humaines en pharmacie. Combine intelligence conversationnelle et analyse décisionnelle pour optimiser la planification, la conformité réglementaire et l'administration RH.

---

## 🏗️ Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                    STREAMLIT FRONTEND                        │
│  ┌──────┐ ┌──────┐ ┌────────┐ ┌────────┐ ┌──────┐ ┌─────┐ │
│  │Dashbd│ │ Chat │ │Planning│ │Absences│ │Compli│ │Prévi│ │
│  └──┬───┘ └──┬───┘ └───┬────┘ └───┬────┘ └──┬───┘ └──┬──┘ │
└─────┼────────┼─────────┼──────────┼─────────┼────────┼────┘
      │        │         │          │         │        │
┌─────┴────────┴─────────┴──────────┴─────────┴────────┴────┐
│                    FASTAPI BACKEND                          │
│  ┌─────────────────────────────────────────────────────┐   │
│  │              ORCHESTRATEUR AGENT (LangGraph)         │   │
│  │  ┌───────────┐ ┌───────────┐ ┌───────────────────┐ │   │
│  │  │ Scheduling│ │ Forecaster│ │ Admin Automator    │ │   │
│  │  │ Optimizer │ │           │ │ (Leave/Onboarding) │ │   │
│  │  └───────────┘ └───────────┘ └───────────────────┘ │   │
│  │  ┌───────────┐ ┌───────────┐ ┌───────────────────┐ │   │
│  │  │  Comms    │ │Compliance │ │  Decision Engine   │ │   │
│  │  │   Hub     │ │ Guardian  │ │  (Explainable AI)  │ │   │
│  │  └───────────┘ └───────────┘ └───────────────────┘ │   │
│  └─────────────────────────────────────────────────────┘   │
│  ┌────────────┐ ┌──────────────┐ ┌──────────────────────┐ │
│  │ LLM Service│ │  DB Service  │ │ Notification Service │ │
│  └────────────┘ └──────────────┘ └──────────────────────┘ │
└────────────────────────┬──────────────────────────────────┘
                         │
┌────────────────────────┴──────────────────────────────────┐
│                    SQLite DATABASE                          │
│  ┌──────────┐ ┌──────────┐ ┌────────┐ ┌────────────────┐ │
│  │Employees │ │Schedules │ │ Leaves │ │ComplianceChecks│ │
│  └──────────┘ └──────────┘ └────────┘ └────────────────┘ │
└───────────────────────────────────────────────────────────┘
```

## ✨ Fonctionnalités

### 🤖 Agents Intelligents
- **Planification Optimisée** — Génère des plannings respectant les contraintes pharmaceutiques
- **Prévision de Charge** — Anticipe les périodes de suractivité (grippe, COVID, rentrée)
- **Automatisation RH** — Gère congés, absences, onboarding automatiquement
- **Communication Interne** — Rédige annonces, résumés de réunion, mémos
- **Conformité Réglementaire** — Vérifie en continu le respect du Code du travail et de l'Ordre des pharmaciens

### 📊 Moteur de Décision Explicable
- Pondération multi-critères (conformité 35%, besoin opérationnel 30%, préférence 20%, équité 15%)
- Justification en langage naturel de chaque décision
- Alternatives classées par score
- Piste d'audit complète

### 🖥️ Interface Streamlit
- Dashboard avec KPIs en temps réel
- Chat conversationnel avec l'agent
- Vues planning, absences, conformité, prévisions, employés

---

## 🚀 Installation

### Prérequis
- Python 3.11+
- pip ou poetry

### Installation rapide

```bash
# 1. Cloner le projet
git clone https://github.com/your-org/pharma-hr-agent.git
cd pharma-hr-agent

# 2. Créer un environnement virtuel
python -m venv venv
source venv/bin/activate  # Linux/Mac
# ou
venv\Scripts\activate     # Windows

# 3. Installer les dépendances
pip install -r requirements.txt

# 4. Configurer les variables d'environnement
cp .env.example .env
# Éditer .env avec vos clés API

# 5. Initialiser la base de données
python -c "from src.services.database_service import DatabaseService; DatabaseService().initialize()"

# 6. Lancer l'API backend
uvicorn src.main:app --reload --port 8000

# 7. Lancer l'interface Streamlit (nouveau terminal)
streamlit run streamlit_app/app.py --server.port 8501
```

### 🐳 Avec Docker

```bash
docker-compose up --build
```

L'application sera disponible sur :
- **Streamlit UI** : http://localhost:8501
- **API FastAPI** : http://localhost:8000
- **API Docs** : http://localhost:8000/docs

---

## 🏗️ Structure du Projet

```
pharma-hr-agent/
├── src/
│   ├── main.py                    # Point d'entrée FastAPI
│   ├── config/
│   │   ├── __init__.py
│   │   └── settings.py            # Configuration centralisée
│   ├── models/
│   │   ├── __init__.py
│   │   ├── employee.py            # Modèles employés
│   │   ├── schedule.py            # Modèles planning
│   │   ├── leave.py               # Modèles congés
│   │   └── compliance.py          # Modèles conformité
│   ├── agent/
│   │   ├── __init__.py
│   │   ├── core.py                # Orchestrateur multi-agents
│   │   ├── decision_engine.py     # Moteur de décision explicable
│   │   ├── conversation_manager.py # Gestion conversation
│   │   └── prompt_templates.py    # Templates de prompts
│   ├── modules/
│   │   ├── __init__.py
│   │   ├── scheduling.py          # Agent planification
│   │   ├── leave_management.py    # Agent gestion congés
│   │   ├── compliance.py          # Agent conformité
│   │   ├── forecasting.py         # Agent prévisions
│   │   └── communication.py       # Agent communication
│   ├── services/
│   │   ├── __init__.py
│   │   ├── llm_service.py         # Service LLM (OpenAI/Claude)
│   │   └── database_service.py    # Service base de données
│   ├── knowledge_base/
│   │   ├── __init__.py
│   │   ├── pharmacy_regulations.py # Réglementations pharmaceutiques
│   │   └── job_roles.py           # Fiches de poste
│   └── utils/
│       ├── __init__.py
│       ├── logger.py
│       └── validators.py
├── data/
│   ├── sample_employees.json
│   ├── sample_schedules.json
│   └── compliance_checklist.json
├── streamlit_app/
│   ├── app.py                     # Application Streamlit principale
│   └── pages/
│       ├── dashboard.py
│       ├── chat.py
│       ├── planning.py
│       ├── absences.py
│       ├── compliance_view.py
│       ├── forecasting_view.py
│       └── employees.py
├── tests/
│   ├── __init__.py
│   ├── test_decision_engine.py
│   ├── test_compliance.py
│   └── test_scheduling.py
├── .env.example
├── requirements.txt
├── Dockerfile
├── docker-compose.yml
└── README.md
```

---

## 🧪 Tests

```bash
# Lancer tous les tests
pytest tests/ -v

# Lancer un test spécifique
pytest tests/test_decision_engine.py -v

# Avec couverture
pytest tests/ --cov=src --cov-report=html
```

---

## 📋 Variables d'Environnement

| Variable | Description | Défaut |
|----------|-------------|--------|
| `OPENAI_API_KEY` | Clé API OpenAI | — |
| `ANTHROPIC_API_KEY` | Clé API Anthropic (Claude) | — |
| `LLM_PROVIDER` | Fournisseur LLM (`openai` ou `anthropic`) | `openai` |
| `LLM_MODEL` | Modèle à utiliser | `gpt-4o` |
| `DATABASE_URL` | Chemin SQLite | `sqlite:///data/pharma_hr.db` |
| `LOG_LEVEL` | Niveau de log | `INFO` |
| `PHARMACY_NAME` | Nom de la pharmacie | `Pharmacie Centrale` |

---

## 🤝 Contribution

1. Fork le projet
2. Créer une branche (`git checkout -b feature/amazing-feature`)
3. Commit (`git commit -m 'Add amazing feature'`)
4. Push (`git push origin feature/amazing-feature`)
5. Ouvrir une Pull Request

---

## 📄 Licence

Ce projet est sous licence MIT. Voir le fichier [LICENSE](LICENSE) pour plus de détails.

---

## 👥 Équipe

Développé dans le cadre du challenge IA — Agent Intelligent pour le secteur pharmaceutique.

---

*PharmaHR Agent — Intelligent, Conforme, Humain.* 🏥
