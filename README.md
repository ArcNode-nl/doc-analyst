# doc-analyst

Upload a CSV, Excel, or PDF → instant AI analysis + chat interface.

## Deploy op Streamlit Cloud

1. Push deze repo naar GitHub (public of private)
2. Ga naar [share.streamlit.io](https://share.streamlit.io)
3. Koppel je GitHub repo, stel `app.py` in als entry point
4. Ga naar **Settings → Secrets** en voeg toe:

```toml
ANTHROPIC_API_KEY = "sk-ant-..."
```

5. Deploy — klaar.

## Lokaal draaien

```bash
pip install -r requirements.txt

# Maak .streamlit/secrets.toml aan:
mkdir -p .streamlit
echo 'ANTHROPIC_API_KEY = "sk-ant-..."' > .streamlit/secrets.toml

streamlit run app.py
```

## Stack

- Streamlit — UI + hosting
- pandas / openpyxl — CSV/Excel parsing
- pdfplumber — PDF text extraction
- Anthropic Claude API — analyse + chat
