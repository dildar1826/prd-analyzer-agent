# PRD Guardian — Requirements Analysis Agent

PRD Guardian is an AI-powered requirements analysis tool built with Python and Streamlit. It analyzes Product Requirements Documents (PRDs) to identify ambiguities, missing information, incomplete requirements, inconsistencies, and potential risks.

The tool generates a structured analysis report and allows users to download the results as a PDF.

## Features

- **Document Upload:** Upload PRDs in PDF or TXT format.
- **AI-Powered Analysis:** Uses Google's Gemini API to evaluate document quality.
- **Quality Assessment:** Evaluates requirements across five dimensions:
  - Clarity and Unambiguity
  - Functional Completeness
  - Non-Functional and Security Rigor
  - Acceptance Criteria and Testability
  - Consistency and Edge Cases
- **Defect Detection:** Identifies problematic requirements and explains their potential impact.
- **Requirement Rewriting:** Suggests improved versions of unclear or defective requirements.
- **Stakeholder Questions:** Identifies missing information that requires clarification.
- **Acceptance Criteria:** Suggests testable acceptance criteria.
- **PDF Reports:** Generates downloadable reports containing analysis findings and recommendations.
- **API Configuration:** Supports a default Gemini API key through Streamlit Secrets and optional user-provided API keys.

## Technology Stack

| Technology | Purpose |
|---|---|
| Python | Application logic |
| Streamlit | Web interface |
| Google Gemini API | AI-powered PRD analysis |
| PyPDF | PDF text extraction |
| ReportLab | PDF report generation |

## Project Structure

```text
prd-analyzer-agent/
│
├── agent.py
├── requirements.txt
├── README.md
└── .gitignore
```

## Installation and Local Setup

### 1. Clone the repository

```bash
git clone https://github.com/YOUR_USERNAME/prd-analyzer-agent.git
cd prd-analyzer-agent
```

### 2. Create a virtual environment

```bash
python3 -m venv .venv
```

### 3. Activate the environment

Linux/macOS:

```bash
source .venv/bin/activate
```

Windows:

```bash
.venv\Scripts\activate
```

### 4. Install dependencies

```bash
pip install -r requirements.txt
```

### 5. Configure the Gemini API key

Obtain a Gemini API key from [Google AI Studio](https://aistudio.google.com/).

For local development, configure Streamlit Secrets.

Create this file:

```text
.streamlit/secrets.toml
```

Add:

```toml
GEMINI_API_KEY = "YOUR_ACTUAL_GEMINI_API_KEY"
```

Keep this file private. Never commit it to GitHub.

### 6. Run the application

```bash
streamlit run agent.py
```

The application will open in your browser.

## Deployment

The application can be deployed using [Streamlit Community Cloud](https://share.streamlit.io/).

1. Push the project to a GitHub repository.
2. Connect the repository to Streamlit Community Cloud.
3. Select `agent.py` as the application entry point.
4. Open the application's Secrets settings.
5. Add your Gemini API key:

```toml
GEMINI_API_KEY = "YOUR_ACTUAL_GEMINI_API_KEY"
```

6. Deploy the application.

Streamlit Secrets keeps the default API key outside the public source code.

## How It Works

1. The user uploads a PRD document.
2. The application extracts its text.
3. The extracted content is sent to Google's Gemini API with a specialized requirements-analysis prompt.
4. Gemini evaluates the document and identifies potential defects and missing information.
5. The application presents the structured analysis.
6. The user can download the generated PDF report.

## Limitations

- Analysis quality depends on the quality and completeness of the uploaded document.
- Scanned PDFs may require OCR before their contents can be extracted.
- AI-generated findings can contain incorrect judgments and should be reviewed by a human.
- The tool does not replace formal requirements validation or stakeholder approval.
- API availability and usage are subject to Google's API limits and policies.

## Security

- API keys should be stored in Streamlit Secrets or entered through the optional API configuration field.
- Never commit credentials to GitHub.
- Do not expose API keys in application logs or generated reports.
- Rotate any API key that has been accidentally exposed.

## License

No license has been specified yet. All rights remain with the copyright holder unless a license is added to this repository.


