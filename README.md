# doc-analyst

Upload a CSV, Excel, or PDF and get an instant AI-generated analysis, plus a chat interface to ask follow-up questions about the file — no manual digging through rows or pages.

## Deploy op Streamlit Cloud

1. Push deze repo naar GitHub (public of private)
2. Ga naar [share.streamlit.io](https://share.streamlit.io)
3. Koppel je GitHub repo, stel `app.py` in als entry point
4. Ga naar **Settings → Secrets** en voeg toe:

```toml
ANTHROPIC_API_KEY = "sk-ant-..."
APP_PASSWORD = "kies-hier-een-wachtwoord"
```

5. Deploy — klaar.

## Lokaal draaien

```bash
pip install -r requirements.txt

# Maak .streamlit/secrets.toml aan:
mkdir -p .streamlit
cat > .streamlit/secrets.toml << 'TOML'
ANTHROPIC_API_KEY = "sk-ant-..."
APP_PASSWORD = "kies-hier-een-wachtwoord"
TOML

streamlit run app.py
```

> `.streamlit/secrets.toml` bevat je echte API key — zorg dat die in `.gitignore` staat voordat je commit.

## Stack

- Streamlit — UI + hosting
- pandas / openpyxl — CSV/Excel parsing
- pdfplumber — PDF text extraction
- Anthropic Claude API — analyse + chat
