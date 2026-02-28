<p align="center">
  <img src="https://img.shields.io/badge/🏥-PharmaHR%20Agent-2E7D32?style=for-the-badge&labelColor=1B5E20" alt="PharmaHR Agent"/>
</p>

<h1 align="center">💊 PharmaHR Agent</h1>
<h3 align="center">Assistant RH Intelligent pour Pharmacies — Propulsé par l'IA</h3>

<p align="center">
  <a href="https://python.org"><img src="https://img.shields.io/badge/Python-3.11+-3776AB?style=flat-square&logo=python&logoColor=white" alt="Python"/></a>
  <a href="https://fastapi.tiangolo.com"><img src="https://img.shields.io/badge/FastAPI-0.104+-009688?style=flat-square&logo=fastapi&logoColor=white" alt="FastAPI"/></a>
  <a href="https://streamlit.io"><img src="https://img.shields.io/badge/Streamlit-1.29+-FF4B4B?style=flat-square&logo=streamlit&logoColor=white" alt="Streamlit"/></a>
  <a href="#"><img src="https://img.shields.io/badge/LangChain-🦜-1C3C3C?style=flat-square" alt="LangChain"/></a>
  <a href="#"><img src="https://img.shields.io/badge/License-MIT-yellow?style=flat-square" alt="MIT"/></a>
</p>

<p align="center">
  <b>Un agent IA multi-modules qui révolutionne la gestion RH en pharmacie.</b><br/>
  Planification intelligente · Conformité réglementaire · Moteur de décision explicable · Chat IA conversationnel
</p>

---

## 🎯 Le Problème

Les pharmacies font face à des **défis RH uniques** : obligation de présence d'un pharmacien diplômé en permanence, respect strict du Code du travail, gestion des 35h, DPC obligatoire, sous-effectif chronique… Les outils RH généralistes ne répondent pas à ces contraintes spécifiques.

**PharmaHR Agent** est la réponse : un **assistant IA spécialisé** qui comprend les règles métier pharmaceutiques et automatise la gestion RH tout en garantissant la conformité.

---

## ✨ Fonctionnalités Clés

| Module | Description | Technologie |
|:------:|:------------|:-----------:|
| 🤖 **Chat IA** | Dialogue en langage naturel pour toute question RH | LangChain + GPT-4o |
| 📅 **Planification** | Génération automatique de plannings conformes | Algorithme d'optimisation |
| 🏖️ **Congés & Absences** | Traitement intelligent des demandes avec analyse d'impact | Moteur de décision |
| ⚖️ **Conformité** | Vérification continue des obligations réglementaires | Base de connaissances |
| 📈 **Prévisions** | Anticipation des pics d'activité (grippe, COVID, rentrée) | Analyse saisonnière |
| 👥 **Gestion Employés** | Fiches complètes avec diplômes, certifications, soldes | SQLite + Pydantic |
| 💬 **Communication** | Rédaction automatique d'annonces et mémos internes | LLM |

### 🧠 Moteur de Décision Explicable

Chaque décision est **transparente et justifiée** grâce à une pondération multi-critères :

```
┌─────────────────────────────────────────────────────┐
│         PONDÉRATION DES DÉCISIONS                   │
│                                                     │
│  ⚖️  Conformité légale .............. 35%           │
│  🏥  Besoin opérationnel ............ 30%           │
│  👤  Préférence employé ............. 20%           │
│  ⚖️  Équité entre employés ......... 15%           │
└─────────────────────────────────────────────────────┘
```

---

## 📸 Captures d'Écran

### 🏠 Tableau de Bord Principal

> Vue d'ensemble en temps réel : KPIs critiques, effectifs du jour, alertes de conformité et indicateurs de performance RH — tout en un coup d'œil.

<p align="center">
  <img src="Screenshots/dashboard.png" alt="Tableau de bord PharmaHR" width="100%"/>
</p>

---

### 💬 Chat IA — Assistant Conversationnel

> Posez vos questions en langage naturel : « Qui travaille aujourd'hui ? », « Combien de CP reste-t-il à Marie ? ». L'agent analyse la base de données en temps réel et répond avec des données concrètes.

<p align="center">
  <img src="Screenshots/chatAI.png" alt="Chat IA PharmaHR" width="100%"/>
</p>

---

### 📅 Planning — Vue Hebdomadaire

> Planning interactif sous forme de diagramme de Gantt. Chaque créneau est coloré par rôle (pharmacien titulaire, adjoint, préparateur, étudiant, rayonniste) avec vérification automatique des contraintes réglementaires.

<p align="center">
  <img src="Screenshots/planning.png" alt="Planning hebdomadaire" width="100%"/>
</p>

---

### 📆 Outlook Mensuel

> Vision macro du mois : charge de travail par jour, identification des périodes en sous-effectif et suivi global de la couverture pharmaceutique sur l'ensemble du mois.

<p align="center">
  <img src="Screenshots/outlookMensuel.png" alt="Outlook mensuel" width="100%"/>
</p>

---

### 🏖️ Absences & Congés

> Gestion complète des demandes de congés : tableau de bord des absences, répartition par type (CP, RTT, maladie, formation), calendrier Gantt des absences approuvées et soldes de congés de chaque employé.

<p align="center">
  <img src="Screenshots/Absences&Congés.png" alt="Gestion des absences et congés" width="100%"/>
</p>

---

### ⚖️ Conformité Réglementaire

> Audit automatique et continu du respect des obligations : présence pharmacien, heures de travail, repos inter-postes, DPC à jour. Score de conformité global avec détail par catégorie et plan d'actions correctives.

<p align="center">
  <img src="Screenshots/ConformitéRéglementaire.png" alt="Conformité réglementaire" width="100%"/>
</p>

---

### 📈 Prévisions d'Activité

> Anticipation intelligente des pics de fréquentation : saison grippale, période COVID, rentrée scolaire. Recommandations automatiques d'ajustement des effectifs pour chaque période critique.

<p align="center">
  <img src="Screenshots/Prévisions .png" alt="Prévisions d'activité" width="100%"/>
</p>

---

### 🌡️ Analyse de Saisonnalité

> Modélisation des tendances saisonnières d'activité pharmaceutique : identification des patterns récurrents et projection sur les mois à venir pour une planification proactive des ressources.

<p align="center">
  <img src="Screenshots/saisonnalité.png" alt="Analyse de saisonnalité" width="100%"/>
</p>

---

### 👥 Liste des Employés

> Annuaire complet de l'équipe avec filtres par rôle, type de contrat et statut. Vue synthétique avec indicateurs visuels pour les certifications expirantes et les alertes RH.

<p align="center">
  <img src="Screenshots/Employés.png" alt="Liste des employés" width="100%"/>
</p>

---

### 📋 Fiche Employé Détaillée

> Profil complet de chaque collaborateur : informations personnelles, diplômes et certifications avec dates de validité, solde de congés en temps réel (CP, RTT, maladie, formation) et disponibilités hebdomadaires.

<p align="center">
  <img src="Screenshots/FicheEmployé.png" alt="Fiche employé détaillée" width="100%"/>
</p>

---

## 🏗️ Architecture Technique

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

---

## 🚀 Installation & Lancement

### Prérequis

- **Python 3.11+**
- **pip** ou **poetry**

### ⚡ Démarrage Rapide

```bash
# 1. Cloner le projet
git clone https://github.com/soulaimamahbouba/PharmaHR.git
cd PharmaHR

# 2. Créer un environnement virtuel
python -m venv venv
source venv/bin/activate        # Linux/Mac
venv\Scripts\activate           # Windows

# 3. Installer les dépendances
pip install -r requirements.txt

# 4. Configurer les variables d'environnement
cp .env.example .env
# Éditer .env avec vos clés API (optionnel — fonctionne en mode démo sans clé)

# 5. Lancer l'API backend
uvicorn src.main:app --reload --port 8000

# 6. Lancer l'interface Streamlit (nouveau terminal)
streamlit run streamlit_app/app.py --server.port 8501
```

### 🐳 Avec Docker

```bash
docker-compose up --build
```

| Service | URL |
|---------|-----|
| 🖥️ **Interface Streamlit** | http://localhost:8501 |
| ⚙️ **API FastAPI** | http://localhost:8000 |
| 📖 **Documentation API** | http://localhost:8000/docs |

> 💡 **Mode Démonstration** : L'application fonctionne sans clé API avec des données de démo et des réponses intelligentes basées sur les données réelles de la base.

---

## 🗂️ Structure du Projet

```
PharmaHR/
├── 📁 src/
│   ├── main.py                         # Point d'entrée FastAPI
│   ├── 📁 agent/
│   │   ├── core.py                     # 🧠 Orchestrateur multi-agents
│   │   ├── decision_engine.py          # ⚖️ Moteur de décision explicable
│   │   ├── conversation_manager.py     # 💬 Gestion de conversation
│   │   └── prompt_templates.py         # 📝 Templates de prompts
│   ├── 📁 modules/
│   │   ├── scheduling.py               # 📅 Agent planification
│   │   ├── leave_management.py         # 🏖️ Agent gestion congés
│   │   ├── compliance.py               # ⚖️ Agent conformité
│   │   ├── forecasting.py              # 📈 Agent prévisions
│   │   └── communication.py            # 💬 Agent communication
│   ├── 📁 models/                      # Modèles Pydantic
│   ├── 📁 services/                    # Services (LLM, DB)
│   ├── 📁 knowledge_base/             # Base de connaissances pharma
│   └── 📁 utils/                       # Utilitaires
├── 📁 streamlit_app/
│   ├── app.py                          # Application Streamlit
│   └── 📁 views/                       # 7 vues interactives
├── 📁 data/                            # Données de démonstration
├── 📁 tests/                           # Tests unitaires
├── 📁 Screenshots/                     # Captures d'écran
├── .env.example                        # Template de configuration
├── requirements.txt                    # Dépendances Python
├── Dockerfile                          # Image Docker
├── docker-compose.yml                  # Orchestration Docker
└── README.md
```

---

## 🧪 Tests

```bash
# Lancer tous les tests
pytest tests/ -v

# Test spécifique
pytest tests/test_decision_engine.py -v

# Avec couverture de code
pytest tests/ --cov=src --cov-report=html
```

---

## ⚙️ Configuration

| Variable | Description | Défaut |
|:---------|:------------|:------:|
| `LLM_PROVIDER` | Fournisseur LLM (`openai` / `anthropic`) | `openai` |
| `LLM_MODEL` | Modèle à utiliser | `gpt-4o` |
| `OPENAI_API_KEY` | Clé API OpenAI | — |
| `ANTHROPIC_API_KEY` | Clé API Anthropic | — |
| `DATABASE_URL` | Chemin base de données | `sqlite:///data/pharma_hr.db` |
| `PHARMACY_NAME` | Nom de la pharmacie | `Pharmacie Centrale` |
| `LOG_LEVEL` | Niveau de journalisation | `INFO` |

---

## 🛡️ Conformité Réglementaire Intégrée

PharmaHR Agent intègre nativement les règles suivantes :

- ✅ **Présence pharmacien obligatoire** — Au moins 1 pharmacien diplômé à tout moment d'ouverture
- ✅ **Durée du travail** — Max 35h/semaine (44h avec dérogation exceptionnelle)
- ✅ **Repos inter-postes** — Minimum 11h de repos entre deux créneaux
- ✅ **DPC obligatoire** — Vérification des certifications de développement professionnel continu
- ✅ **Manipulation substances contrôlées** — Seuls les rôles autorisés (pharmacien, préparateur)

---

## 🤝 Contribution

1. **Fork** le projet
2. Créer une branche (`git checkout -b feature/amazing-feature`)
3. **Commit** (`git commit -m 'Add amazing feature'`)
4. **Push** (`git push origin feature/amazing-feature`)
5. Ouvrir une **Pull Request**

---

## 📄 Licence

Distribué sous licence **MIT**. Voir [LICENSE](LICENSE) pour plus de détails.

---

## 👥 Équipe

Développé avec ❤️ dans le cadre du **Challenge IA — Nuit de l'IA 2025**

---

<p align="center">
  <b>PharmaHR Agent — Intelligent · Conforme · Humain 💊</b>
</p>
