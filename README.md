# doc-analyst

Upload a CSV, Excel, or PDF and get an instant AI-generated analysis, plus a chat interface to ask follow-up questions about the file — no manual digging through rows or pages.

## Deploy on Streamlit Cloud

1. Push this repo to GitHub (public or private)
2. Go to [share.streamlit.io](https://share.streamlit.io)
3. Connect your GitHub repo, set `app.py` as the entry point
4. Go to **Settings → Secrets** and add:

```toml
ANTHROPIC_API_KEY = "sk-ant-..."
APP_PASSWORD = "choose-a-password-here"
```

5. Deploy — done.

## Run locally

```bash
pip install -r requirements.txt

# Create .streamlit/secrets.toml:
mkdir -p .streamlit
cat > .streamlit/secrets.toml << 'TOML'
ANTHROPIC_API_KEY = "sk-ant-..."
APP_PASSWORD = "choose-a-password-here"
TOML

streamlit run app.py
```

> `.streamlit/secrets.toml` contains your real API key — make sure it's in `.gitignore` before you commit.

## Stack

- Streamlit — UI + hosting
- pandas / openpyxl — CSV/Excel parsing
- pdfplumber — PDF text extraction
- Anthropic Claude API — analysis + chat
