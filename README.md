
## ☁️ Render deployment (Free)

This repository can be deployed as a Streamlit web service on Render:

- Runtime: Python
- Python version: 3.12.8 (pinned in `.python-version`)
- Root directory: repository root
- Build command: `pip install -r requirements.txt`
- Start command: `streamlit run app/main.py --server.address 0.0.0.0 --server.port $PORT --server.headless true`
- Plan: Free
- Region: Singapore

**Storage limitation:** the app uses a local SQLite database under `data/database/`. Render Free web services use ephemeral filesystems, so database contents (including newly registered accounts and transactions) can be lost when the service restarts or redeploys. This deployment is suitable for a portfolio demonstration with synthetic guest data, not durable personal financial records. Persistent production use requires a persistent storage/database service.
