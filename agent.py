
import streamlit as st
from google import genai
from google.genai import types
from pypdf import PdfReader
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table,
    TableStyle, PageBreak
)
from xml.sax.saxutils import escape
from io import BytesIO
from datetime import datetime
from streamlit.errors import StreamlitSecretNotFoundError
import json
import re

# =====================================================
# PAGE CONFIGURATION
# =====================================================

st.set_page_config(
    page_title="PRD Guardian",
    page_icon="🛡️",
    layout="wide"
)

APP_NAME = "PRD Guardian"
MODEL = "gemini-3.5-flash"
try:
    DEFAULT_API_KEY = st.secrets.get("GEMINI_API_KEY", "")
except StreamlitSecretNotFoundError:
    DEFAULT_API_KEY = ""

st.markdown("""
<style>
    .stApp {
        background: #101318;
        color: #E8EAED;
    }

    section[data-testid="stSidebar"] {
        background: #171B22;
    }

    .hero {
        padding: 28px;
        border: 1px solid #303744;
        border-radius: 14px;
        background: #171D26;
        margin-bottom: 24px;
    }

    .hero h1 {
        color: #F1F5F9;
        font-size: 32px;
        margin-bottom: 5px;
    }

    .hero p {
        color: #9CA3AF;
        margin: 0;
    }

    .metric {
        background: #191F29;
        border: 1px solid #303744;
        padding: 18px;
        border-radius: 12px;
    }

    .metric-label {
        color: #9CA3AF;
        font-size: 13px;
    }

    .metric-value {
        color: #F8FAFC;
        font-size: 30px;
        font-weight: 700;
    }

    .issue {
        background: #191F29;
        border: 1px solid #303744;
        border-radius: 10px;
        padding: 18px;
        margin-bottom: 12px;
    }

    .muted {
        color: #9CA3AF;
    }

    div.stButton > button {
        background: #D97706;
        color: white;
        border: none;
        border-radius: 8px;
        min-height: 45px;
        font-weight: 600;
    }

    div.stButton > button:hover {
        background: #B45309;
        color: white;
    }
</style>
""", unsafe_allow_html=True)


# =====================================================
# PROMPT
# =====================================================

SYSTEM_PROMPT = """
You are a senior Business Analyst and Software Requirements
Engineering specialist performing a professional PRD audit.

Audit the supplied PRD critically. Assess clarity, ambiguity,
functional completeness, business logic, consistency, feasibility,
security, non-functional requirements and testability.

Rules:
- Give "This is not a PRD" if the input is not a PRD.
- Base findings strictly on the supplied document.
- Never invent missing content or claim something is absent
  without checking the document.
- Quote exact evidence and identify its section when possible.
- Distinguish genuine defects from optional improvements.
- Do not criticize a requirement merely because it lacks
  implementation details that are not necessary at PRD level.
- Prioritize findings: CRITICAL, HIGH, MEDIUM or LOW.
- Give practical corrections, not generic advice.
- Do not rewrite the entire PRD.
- Do not assume technologies or business rules not specified.
- If information requires stakeholder clarification, say so.
- Score honestly. Do not inflate the quality score.
- Avoid duplicate findings.

Return ONLY valid JSON using this structure:

{
  "document_summary": "Concise summary",
  "overall_assessment": "Professional engineering assessment",
  "quality_score": 0,
  "rubric": [
    {
      "dimension": "Clarity & Unambiguity",
      "score": 0,
      "max_score": 20,
      "comment": "Explanation"
    }
  ],
  "issues": [
    {
      "id": "ISSUE-001",
      "severity": "HIGH",
      "category": "Acceptance Criteria",
      "title": "Issue title",
      "section": "Document section",
      "evidence": "Exact quotation or clearly state missing evidence",
      "explanation": "What is wrong",
      "why_it_matters": "Why this matters",
      "impact": "Potential consequence",
      "solution": "Specific recommended correction"
    }
  ],
  "recommendations": [
    "Actionable recommendation"
  ],
  "next_steps": [
    "Prioritized next step"
  ],
  "owner_questions": [
    "Question requiring stakeholder clarification"
  ],
  "rewrites": [
    {
      "section": "Section reference",
      "original": "Original requirement",
      "rewritten": "Improved requirement",
      "reason": "Why it is better"
    }
  ],
  "acceptance_criteria": [
    {
      "requirement": "Requirement ID or name",
      "criteria": [
        "Given ... When ... Then ..."
      ]
    }
  ],
  "additional_requirements": [
    "Suggested additional requirement"
  ]
}

Scoring:
- Include five rubric dimensions, each out of 20:
  Clarity & Unambiguity, Functional Completeness,
  Non-Functional & Security Rigor, Acceptance Criteria &
  Testability, Consistency & Edge Cases.
- quality_score must equal the sum of the five rubric scores.
- Include only meaningful findings.
- If no genuine issues exist, return an empty issues array.
- Rewrites and additional requirements must be suggestions,
  not claims about existing document content.
"""


# =====================================================
# DOCUMENT EXTRACTION
# =====================================================

def extract_text(uploaded_file):

    extension = uploaded_file.name.lower().split(".")[-1]

    if extension == "pdf":
        reader = PdfReader(uploaded_file)
        pages = []

        for page in reader.pages:
            pages.append(page.extract_text() or "")

        return "\n".join(pages)

    if extension == "txt":
        return uploaded_file.getvalue().decode(
            "utf-8-sig",
            errors="replace"
        )

    raise ValueError("Only PDF and TXT files are supported.")


# =====================================================
# GEMINI ANALYSIS
# =====================================================

def analyze_prd(document_text, api_key):

    client = genai.Client(api_key=api_key)

    prompt = f"""
{SYSTEM_PROMPT}

Analyze the following PRD:

========== PRD START ==========

{document_text}

=========== PRD END ===========
"""

    response = client.models.generate_content(
        model=MODEL,
        contents=prompt,
        config=types.GenerateContentConfig(
            temperature=0.2,
            response_mime_type="application/json",
            max_output_tokens=8192
        )
    )

    if not response.text:
        raise ValueError("Gemini returned an empty response.")

    result_text = response.text.strip()

    # Remove accidental Markdown fences
    result_text = re.sub(
        r"^```(?:json)?\s*|\s*```$",
        "",
        result_text
    )

    return json.loads(result_text)


# =====================================================
# PDF REPORT GENERATION
# =====================================================

def make_pdf(data, filename):

    buffer = BytesIO()

    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=19 * mm,
        leftMargin=19 * mm,
        topMargin=19 * mm,
        bottomMargin=19 * mm
    )

    styles = getSampleStyleSheet()

    styles.add(ParagraphStyle(
        name="ReportTitle",
        parent=styles["Title"],
        fontSize=25,
        leading=30,
        textColor=colors.HexColor("#172554"),
        spaceAfter=5
    ))

    styles.add(ParagraphStyle(
        name="Subtitle",
        parent=styles["Normal"],
        fontSize=10,
        textColor=colors.HexColor("#64748B"),
        spaceAfter=18
    ))

    styles.add(ParagraphStyle(
        name="Section",
        parent=styles["Heading2"],
        fontSize=15,
        leading=19,
        textColor=colors.HexColor("#1E3A5F"),
        spaceBefore=18,
        spaceAfter=9
    ))

    styles.add(ParagraphStyle(
        name="Subheading",
        parent=styles["Heading3"],
        fontSize=11,
        leading=14,
        textColor=colors.HexColor("#334155"),
        spaceBefore=9,
        spaceAfter=5
    ))

    styles.add(ParagraphStyle(
        name="BodyCustom",
        parent=styles["BodyText"],
        fontSize=9,
        leading=14,
        textColor=colors.HexColor("#334155"),
        spaceAfter=7
    ))

    styles.add(ParagraphStyle(
        name="SmallCustom",
        parent=styles["BodyText"],
        fontSize=8,
        leading=11,
        textColor=colors.HexColor("#64748B")
    ))

    story = []

    def paragraph(text, style="BodyCustom"):
        if text is None:
            return

        safe_text = escape(str(text)).replace("\n", "<br/>")
        story.append(Paragraph(safe_text, styles[style]))

    def heading(text):
        story.append(Paragraph(
            escape(str(text)),
            styles["Section"]
        ))

    def bullet_list(items):
        for item in items or []:
            story.append(Paragraph(
                "• " + escape(str(item)),
                styles["BodyCustom"]
            ))

    # COVER / HEADER
    story.append(Paragraph(APP_NAME, styles["ReportTitle"]))
    story.append(Paragraph(
        "Requirements Ambiguity, Completeness &amp; Risk Audit Report",
        styles["Subtitle"]
    ))

    paragraph(f"Document: {filename}")
    paragraph(f"Analyzed: {datetime.now().strftime('%d/%m/%Y %H:%M:%S')}")
    paragraph(f"Engine: Gemini ({MODEL})")
    story.append(Spacer(1, 12))

    # SCORE TABLE
    score = data.get("quality_score", 0)
    issues = data.get("issues", [])

    counts = {
        level: sum(
            1 for issue in issues
            if str(issue.get("severity", "")).upper() == level
        )
        for level in ["CRITICAL", "HIGH", "MEDIUM", "LOW"]
    }

    score_table = Table([
        ["QUALITY SCORE", "TOTAL ISSUES", "CRITICAL", "HIGH", "MEDIUM", "LOW"],
        [
            f"{score}/100",
            str(len(issues)),
            str(counts["CRITICAL"]),
            str(counts["HIGH"]),
            str(counts["MEDIUM"]),
            str(counts["LOW"])
        ]
    ], colWidths=[30*mm, 26*mm, 23*mm, 20*mm, 23*mm, 18*mm])

    score_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1E3A5F")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("BACKGROUND", (0, 1), (-1, 1), colors.HexColor("#EFF6FF")),
        ("TEXTCOLOR", (0, 1), (-1, 1), colors.HexColor("#172554")),
        ("FONTNAME", (0, 0), (-1, -1), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, 0), 7),
        ("FONTSIZE", (0, 1), (-1, 1), 11),
        ("ALIGN", (0, 0), (-1, -1), "CENTER"),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
        ("TOPPADDING", (0, 0), (-1, -1), 10),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 10)
    ]))

    story.append(score_table)

    # SUMMARY
    heading("1. Document Summary & Overall Assessment")

    paragraph("Document Summary", "Subheading")
    paragraph(data.get("document_summary", ""))

    paragraph("Overall Engineering Assessment", "Subheading")
    paragraph(data.get("overall_assessment", ""))

    # RUBRIC
    heading("2. Quality Score Rubric Breakdown")

    rubric = data.get("rubric", [])

    rubric_rows = [["Dimension", "Score", "Assessment"]]

    for item in rubric:
        rubric_rows.append([
            str(item.get("dimension", "")),
            f'{item.get("score", 0)}/{item.get("max_score", 20)}',
            str(item.get("comment", ""))
        ])

    rubric_table = Table(
        rubric_rows,
        colWidths=[45*mm, 20*mm, 95*mm],
        repeatRows=1
    )

    rubric_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1E3A5F")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 8),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#CBD5E1")),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1),
         [colors.white, colors.HexColor("#F1F5F9")]),
        ("TOPPADDING", (0, 0), (-1, -1), 7),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 7)
    ]))

    story.append(rubric_table)

    # ISSUES
    heading(f"3. Detailed Findings ({len(issues)})")

    for issue in issues:

        paragraph(
            f'{issue.get("id", "ISSUE")} | '
            f'{issue.get("severity", "UNSPECIFIED")} | '
            f'{issue.get("category", "General")}',
            "Subheading"
        )

        paragraph(issue.get("title", ""))

        for label, key in [
            ("Relevant Section", "section"),
            ("Evidence", "evidence"),
            ("Explanation", "explanation"),
            ("Why It Matters", "why_it_matters"),
            ("Potential Impact", "impact"),
            ("Recommended Solution", "solution")
        ]:
            value = issue.get(key)

            if value:
                paragraph(f"{label}: {value}")

    # RECOMMENDATIONS
    heading("4. Recommendations & Action Plan")

    paragraph("Most Important Recommendations", "Subheading")
    bullet_list(data.get("recommendations", []))

    paragraph("Recommended Next Steps", "Subheading")
    bullet_list(data.get("next_steps", []))

    # OWNER QUESTIONS
    heading("5. Missing Information — Questions for Product Owner")
    bullet_list(data.get("owner_questions", []))

    # REWRITES
    heading("6. Requirements Recommended for Rewriting")

    for item in data.get("rewrites", []):
        paragraph(item.get("section", ""), "Subheading")
        paragraph("Original: " + str(item.get("original", "")))
        paragraph("Rewritten: " + str(item.get("rewritten", "")))
        paragraph("Reason: " + str(item.get("reason", "")))

    # ACCEPTANCE CRITERIA
    heading("7. Suggested Acceptance Criteria")

    for item in data.get("acceptance_criteria", []):
        paragraph(item.get("requirement", ""), "Subheading")
        bullet_list(item.get("criteria", []))

    # ADDITIONAL REQUIREMENTS
    heading("8. Recommended Additional Requirements")
    bullet_list(data.get("additional_requirements", []))

    story.append(Spacer(1, 15))
    paragraph(
        "This report is AI-generated and should be reviewed by "
        "the product owner and relevant engineering stakeholders. "
        "Scores and findings are assessments, not formal verification.",
        "SmallCustom"
    )

    def footer(canvas, document):
        canvas.saveState()
        canvas.setFont("Helvetica", 8)
        canvas.setFillColor(colors.HexColor("#64748B"))
        canvas.drawString(
            19 * mm, 11 * mm, "Generated by PRD Guardian"
        )
        canvas.drawRightString(
            A4[0] - 19 * mm, 11 * mm,
            f"Page {document.page}"
        )
        canvas.restoreState()

    doc.build(
        story,
        onFirstPage=footer,
        onLaterPages=footer
    )

    buffer.seek(0)
    return buffer.getvalue()


# =====================================================
# DISPLAY HELPERS
# =====================================================

def show_metric(label, value):
    st.markdown(
        f"""
        <div class="metric">
            <div class="metric-label">{label}</div>
            <div class="metric-value">{value}</div>
        </div>
        """,
        unsafe_allow_html=True
    )


# =====================================================
# SIDEBAR
# =====================================================

with st.sidebar:

    st.markdown("## 🛡️ PRD Guardian")
    st.caption("AI-powered requirements auditing")

    st.divider()

    st.markdown("### API Configuration")
    api_key = st.text_input(
        "Gemini API Key (optional)",
        value="",
        type="password",
        placeholder="Leave empty to use the default API key"
    )
    api_key = api_key.strip() or DEFAULT_API_KEY.strip()

    st.caption(f"Model: `{MODEL}`")

    st.divider()

    st.markdown("### Supported files")
    st.write("• PDF documents")
    st.write("• TXT documents")

    st.markdown("### Audit dimensions")
    st.write("""
    - Clarity & ambiguity
    - Functional completeness
    - Security & NFRs
    - Acceptance criteria
    - Consistency & edge cases
    """)

    st.divider()
    st.caption("PRD Guardian · AI Requirements Auditor")


# =====================================================
# MAIN INTERFACE
# =====================================================

st.markdown("""
<div class="hero">
    <h1>🛡️ PRD Guardian</h1>
    <p>Requirements Ambiguity, Completeness & Risk Audit</p>
    <p>Evaluate your PRD before it reaches the engineering team.</p>
</div>
""", unsafe_allow_html=True)

left, right = st.columns([1.4, 1])

with left:
    st.subheader("Upload your PRD")
    uploaded_file = st.file_uploader(
        "Choose a document",
        type=["pdf", "txt"],
        help="Upload a text-based PDF or TXT file."
    )

with right:
    st.subheader("Analysis")
    st.info(
        "The AI will conduct a complete audit across "
        "five quality dimensions."
    )

st.divider()

if uploaded_file:

    st.success(f"Document loaded: {uploaded_file.name}")

    if uploaded_file.size > 15 * 1024 * 1024:
        st.error("File exceeds the 15 MB upload limit.")
        st.stop()

    if st.button("🔍 Analyze PRD", use_container_width=True):

        if not api_key:
            st.error(
                "No Gemini API key is configured. Add GEMINI_API_KEY to "
                "Streamlit Secrets or enter one in the sidebar."
            )
            st.stop()

        try:
            with st.spinner("Extracting document text..."):
                document_text = extract_text(uploaded_file)

            if not document_text.strip():
                st.error(
                    "No text could be extracted. "
                    "This may be a scanned PDF. OCR is not included."
                )
                st.stop()

            if len(document_text) > 100000:
                st.warning(
                    "The document is very large. "
                    "Only its first 100,000 characters will be analyzed. "
                    "The report may therefore be incomplete."
                )
                document_text = document_text[:100000]

            with st.spinner(
                "Gemini is reviewing your requirements. "
                "This may take a little while..."
            ):
                result = analyze_prd(document_text, api_key)

            st.session_state["audit_result"] = result
            st.session_state["audit_filename"] = uploaded_file.name

            st.success("PRD analysis completed successfully.")

        except json.JSONDecodeError:
            st.error(
                "The AI returned an invalid JSON response. "
                "Please try again."
            )

        except Exception as error:
            error_message = str(error)
            for secret in (api_key, DEFAULT_API_KEY):
                if secret:
                    error_message = error_message.replace(secret, "[REDACTED]")
            st.error(f"Analysis failed: {error_message}")


# =====================================================
# RESULTS
# =====================================================

if "audit_result" in st.session_state:

    data = st.session_state["audit_result"]
    filename = st.session_state["audit_filename"]

    st.divider()
    st.markdown("## Audit Results")

    issues = data.get("issues", [])

    score = data.get("quality_score", 0)

    critical = sum(
        1 for x in issues
        if str(x.get("severity", "")).upper() == "CRITICAL"
    )

    high = sum(
        1 for x in issues
        if str(x.get("severity", "")).upper() == "HIGH"
    )

    medium = sum(
        1 for x in issues
        if str(x.get("severity", "")).upper() == "MEDIUM"
    )

    low = sum(
        1 for x in issues
        if str(x.get("severity", "")).upper() == "LOW"
    )

    cols = st.columns(6)

    metrics = [
        ("QUALITY SCORE", f"{score}/100"),
        ("TOTAL ISSUES", len(issues)),
        ("CRITICAL", critical),
        ("HIGH", high),
        ("MEDIUM", medium),
        ("LOW", low)
    ]

    for col, (label, value) in zip(cols, metrics):
        with col:
            show_metric(label, value)

    # SUMMARY
    st.markdown("### 1. Document Summary")
    st.write(data.get("document_summary", ""))

    st.markdown("### Overall Engineering Assessment")
    st.write(data.get("overall_assessment", ""))

    # RUBRIC
    st.markdown("### 2. Quality Score Breakdown")

    for item in data.get("rubric", []):

        dimension = item.get("dimension", "Dimension")
        points = item.get("score", 0)
        maximum = item.get("max_score", 20)

        st.markdown(f"**{dimension} — {points}/{maximum}**")

        if maximum:
            st.progress(
                max(0.0, min(1.0, points / maximum))
            )

        st.caption(item.get("comment", ""))

    # FINDINGS
    st.markdown(f"### 3. Detailed Findings ({len(issues)})")

    severity_colors = {
        "CRITICAL": "🔴",
        "HIGH": "🟠",
        "MEDIUM": "🟡",
        "LOW": "🔵"
    }

    if not issues:
        st.success("No genuine issues were identified by the audit.")

    for issue in issues:

        severity = str(
            issue.get("severity", "UNSPECIFIED")
        ).upper()

        icon = severity_colors.get(severity, "⚪")

        with st.expander(
            f"{icon} {issue.get('id', 'ISSUE')} — "
            f"{issue.get('title', 'Finding')}"
        ):

            st.markdown(
                f"**Severity:** {severity}  \n"
                f"**Category:** {issue.get('category', '')}  \n"
                f"**Section:** {issue.get('section', '')}"
            )

            st.markdown("**Evidence**")
            st.write(issue.get("evidence", ""))

            st.markdown("**Explanation**")
            st.write(issue.get("explanation", ""))

            st.markdown("**Why It Matters**")
            st.write(issue.get("why_it_matters", ""))

            st.markdown("**Potential Impact**")
            st.write(issue.get("impact", ""))

            st.markdown("**Recommended Solution**")
            st.write(issue.get("solution", ""))

    # ACTION PLAN
    st.markdown("### 4. Recommendations & Action Plan")

    tab1, tab2 = st.tabs([
        "Recommendations",
        "Next Steps"
    ])

    with tab1:
        for item in data.get("recommendations", []):
            st.markdown(f"- {item}")

    with tab2:
        for item in data.get("next_steps", []):
            st.markdown(f"- {item}")

    # OWNER QUESTIONS
    st.markdown("### 5. Questions for Product Owner")

    questions = data.get("owner_questions", [])

    if questions:
        for question in questions:
            st.markdown(f"- {question}")
    else:
        st.write("No additional questions identified.")

    # REWRITES
    st.markdown("### 6. Requirements Recommended for Rewriting")

    rewrites = data.get("rewrites", [])

    if rewrites:
        for item in rewrites:
            with st.expander(item.get("section", "Requirement")):
                st.markdown("**Original**")
                st.write(item.get("original", ""))

                st.markdown("**Suggested Rewrite**")
                st.success(item.get("rewritten", ""))

                st.markdown("**Reason**")
                st.write(item.get("reason", ""))
    else:
        st.write("No specific rewrites suggested.")

    # ACCEPTANCE CRITERIA
    st.markdown("### 7. Suggested Acceptance Criteria")

    for item in data.get("acceptance_criteria", []):

        st.markdown(f"**{item.get('requirement', 'Requirement')}**")

        for criterion in item.get("criteria", []):
            st.markdown(f"- {criterion}")

    # ADDITIONAL REQUIREMENTS
    st.markdown("### 8. Additional Requirements")

    for item in data.get("additional_requirements", []):
        st.markdown(f"- {item}")

    # DOWNLOAD
    st.divider()
    st.markdown("## Export Audit Report")

    try:
        pdf_bytes = make_pdf(data, filename)

        st.download_button(
            label="⬇️ Download PDF Audit Report",
            data=pdf_bytes,
            file_name="PRD_Guardian_Audit_Report.pdf",
            mime="application/pdf",
            use_container_width=True
        )

    except Exception as error:
        error_message = str(error)
        for secret in (api_key, DEFAULT_API_KEY):
            if secret:
                error_message = error_message.replace(secret, "[REDACTED]")
        st.error(f"PDF generation failed: {error_message}")

    with st.expander("View raw JSON response"):
        st.json(data)
