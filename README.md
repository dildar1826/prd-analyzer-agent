# prd-analyzer-agent
PRD Analyzer AI agent that checks PRD and finds mistakes in it. Uses python to make PDF.

## Gemini API key

Configure the default Gemini API key in Streamlit Secrets, either in the
deployment settings or in a local `.streamlit/secrets.toml` file:

```toml
GEMINI_API_KEY = "YOUR_ACTUAL_GEMINI_API_KEY"
```

The local secrets file is ignored by Git. The app reads the key directly from
Streamlit Secrets; it does not display or accept API keys through the UI.
