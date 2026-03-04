# Retell Pipeline

This repo contains scaffolding for the Retell automation pipeline assignment.
Today (Week 1 Day 1) we implemented:
- Docker Compose for n8n (SQLite) at `docker-compose.yml`
- Python scripts:
  - `scripts/ingest.py` (runs extractor)
  - `scripts/extract_memo.py` (rule-based extractor -> writes `outputs/accounts/<account_id>/v1/memo.json`)
  - `scripts/gen_agent_spec.py` (generates minimal agent_spec.json v1)
  - `scripts/models.py` (pydantic schema)

How to run (local):
1. Start n8n: `docker-compose up -d`
2. Create Python virtualenv and install dependencies.
3. Run: `python scripts/ingest.py` to generate v1 memo(s).
4. Run: `python scripts/gen_agent_spec.py` to generate `agent_spec.json` v1 files.

Outputs will be written to `outputs/accounts/<account_id>/v1/`.

