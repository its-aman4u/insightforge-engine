<div align="center">
  <h1>⚙️ InsightForge Engine</h1>
  <p><strong>Database-Agnostic Analytics Engine & Automated Data Pipeline</strong></p>

  ![Hits](https://hits.seeyoufarm.com/api/count/incr/badge.svg?url=https%3A%2F%2Fgithub.com%2Fits-aman4u%2Finsightforge-engine&count_bg=%2379C83D&title_bg=%23555555&icon=&icon_color=%23E7E7E7&title=repository+views&edge_flat=false)
  ![License](https://img.shields.io/badge/License-Proprietary-blue)
  ![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)
  ![DuckDB](https://img.shields.io/badge/DuckDB-Analytics-FFEB3B)
  ![Streamlit](https://img.shields.io/badge/Streamlit-UI-FF4B4B?logo=streamlit&logoColor=white)
  ![Security](https://img.shields.io/badge/Zero--Trust-Enforced-red)

  <br />
</div>

## 📖 Executive Summary
**InsightForge** is a highly secure, reusable Data Engineering pipeline and analytics engine. It was built to solve the challenge of extracting operational data from multiple disparate database systems (MySQL, Postgres, SQLite) safely, cleaning it automatically, and serving lightning-fast analytics.

Unlike hardcoded applications, InsightForge is a **client-agnostic engine**. It utilizes a strict Medallion Architecture (Bronze → Silver → Gold) to ensure data immutability and reproducibility. It also features a localized AI Sandbox (via Ollama) to assist in SQL generation and schema research.

---

## 🏗️ Architectural Highlights

### 1. The Medallion Data Pipeline
- 🥉 **Bronze Layer (`data/raw`)**: All data fetched via SSH tunnels is instantly dumped as immutable, timestamped CSV files. This raw data is never deleted, ensuring full auditability.
- 🥈 **Silver Layer (`data/clean`)**: A 10-step cleaning pipeline automatically normalizes data (1NF → 3NF), handles missing values, and fixes temporal formatting.
- 🥇 **Gold Layer (`data/insights` & DuckDB)**: Clean data is loaded into an ultra-fast local DuckDB instance. Frequency-aware analytics (MTD, YTD, WTD) and anomaly detection are performed here without hitting the production source.

### 2. Zero-Trust Read-Only Safety
InsightForge guarantees that production databases will never be mutated.
- The `assert_readonly()` Python decorator intercepts all outgoing queries.
- It hard-blocks all destructive operations (`INSERT`, `UPDATE`, `DELETE`, `DROP`, `ALTER`, `TRUNCATE`).
- Includes **22 automated Pytest safety suites** to guarantee pipeline integrity before deployment.

### 3. Integrated AI Sandbox
- **Research Mode**: Generates safe, compliant MySQL queries based on retrieved client schemas.
- **Analytics Mode**: Translates natural language into local DuckDB SQL for rapid data exploration.
- **Privacy First**: Uses local Ollama LLMs, ensuring no proprietary company data is ever sent to OpenAI or third-party APIs.

---

## 🚀 Quick Start Guide

### Setup using UV (Recommended for Speed)
```bash
# Install the lightning-fast python package manager
pip install uv

# Create virtual environment and install dependencies instantly
uv venv venv --python 3.12
uv pip install -r requirements.txt --python venv\Scripts\python.exe

# Activate environment
venv\Scripts\activate
```

### Configuration & Launch
```bash
# Initialize your environment variables
cp .env.example .env

# Configure your .env with your SSH host, PEM path, and SMTP settings

# Launch the Streamlit Command Center
./start_command_center.bat
```
*(The UI will launch at `http://localhost:8501`)*

---

## 🧪 Running the Safety Suites
Before deploying to a new client, always verify the safety modules:
```bash
venv\Scripts\python.exe -m pytest tests\test_safety.py -v
```
*(Expected Output: 22 passed)*

---

## ⚖️ License & Usage (Strictly Non-Commercial)

This software is provided for **educational and evaluation purposes only**. 
**Commercial use, distribution, or deployment in a production environment is strictly prohibited** without explicit, written approval from the author. 

Please see the [LICENSE](LICENSE) file for complete details. If you wish to use this architecture commercially, please contact me directly for licensing.

---
<div align="center">
  <i>Engineered with precision by <b>Aman Singh</b> (Data Engineering & AI Architect)</i>
</div>
