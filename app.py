"""
LinkedIn Content Agent — Streamlit App

A human-in-the-loop agent that extracts insights from documents
and drafts LinkedIn posts. Every document you upload is automatically
stored in a knowledge base — the more you use it, the better it gets.

Run with: streamlit run app.py
"""

import streamlit as st
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from agent.extract import extract_insights, format_insights_for_display
from agent.draft import draft_post
from agent.refine import refine_post
from agent.knowledge import KnowledgeBase

# ---------------------------------------------------------------------------
# Page config
# ---------------------------------------------------------------------------
st.set_page_config(
    page_title="LinkedIn Content Agent",
    page_icon="✍️",
    layout="wide",
)

# ---------------------------------------------------------------------------
# Styling
# ---------------------------------------------------------------------------
st.markdown(
    """
    <style>
    .category-tag {
        font-size: 0.8rem;
        font-weight: 600;
        color: #666;
        text-transform: uppercase;
        letter-spacing: 0.5px;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

# ---------------------------------------------------------------------------
# Session state
# ---------------------------------------------------------------------------
if "stage" not in st.session_state:
    st.session_state.stage = "upload"
if "insights" not in st.session_state:
    st.session_state.insights = []
if "selected_insights" not in st.session_state:
    st.session_state.selected_insights = []
if "drafts" not in st.session_state:
    st.session_state.drafts = {}
if "document_text" not in st.session_state:
    st.session_state.document_text = ""
if "kb_context" not in st.session_state:
    st.session_state.kb_context = ""

# ---------------------------------------------------------------------------
# Knowledge base (persists across reruns via ChromaDB on disk)
# ---------------------------------------------------------------------------
kb = KnowledgeBase()


# ---------------------------------------------------------------------------
# Helper: extract text from uploaded file
# ---------------------------------------------------------------------------
def extract_text_from_upload(uploaded_file) -> str:
    name = uploaded_file.name.lower()

    if name.endswith((".txt", ".md")):
        return uploaded_file.getvalue().decode("utf-8")

    elif name.endswith(".pdf"):
        try:
            from PyPDF2 import PdfReader
            import io
            reader = PdfReader(io.BytesIO(uploaded_file.getvalue()))
            return "".join(page.extract_text() or "" for page in reader.pages)
        except ImportError:
            st.error("PyPDF2 required for PDFs. Run: pip install PyPDF2")
            return ""

    elif name.endswith(".docx"):
        try:
            from docx import Document
            import io
            doc = Document(io.BytesIO(uploaded_file.getvalue()))
            return "\n".join(p.text for p in doc.paragraphs)
        except ImportError:
            st.error("python-docx required for DOCX. Run: pip install python-docx")
            return ""

    else:
        st.error(f"Unsupported file type: {name}")
        return ""


# ===========================================================================
# Stage 1: Upload
# ===========================================================================
def render_upload_stage():
    st.title("✍️ LinkedIn Content Agent")

    # Show KB status naturally
    doc_count = kb.document_count()
    if doc_count > 0:
        st.markdown(
            f"Upload a document and I'll extract insights — drawing from "
            f"**{doc_count} past document{'s' if doc_count != 1 else ''}** "
            f"in your knowledge base to find richer connections."
        )
    else:
        st.markdown(
            "Upload a document (transcript, memo, notes, ideas) and I'll extract "
            "the most compelling insights for LinkedIn posts. Every document you "
            "upload is saved automatically — the more you use this, the better it gets."
        )

    col1, col2 = st.columns([1, 1])

    with col1:
        st.subheader("📄 Upload a file")
        uploaded_file = st.file_uploader(
            "Supported: .txt, .md, .pdf, .docx",
            type=["txt", "md", "pdf", "docx"],
        )

    with col2:
        st.subheader("📝 Or paste text directly")
        pasted_text = st.text_area(
            "Paste your document, transcript, or idea here:",
            height=300,
            placeholder="e.g., a call transcript, meeting notes, a rough idea...",
        )

    # Optional: name for pasted text (for KB tracking)
    doc_name = ""
    if pasted_text.strip() and not uploaded_file:
        doc_name = st.text_input(
            "Give this document a name (for your records):",
            placeholder="e.g., sales-call-jan-15, product-brainstorm",
        )

    st.divider()

    if st.button("🔍 Extract Insights", type="primary", use_container_width=True):
        # Get document text
        doc_text = ""
        source_name = "pasted-text"

        if uploaded_file:
            doc_text = extract_text_from_upload(uploaded_file)
            source_name = uploaded_file.name
        elif pasted_text.strip():
            doc_text = pasted_text.strip()
            source_name = doc_name.strip() if doc_name.strip() else "pasted-text"

        if not doc_text:
            st.warning("Please upload a file or paste some text first.")
            return

        st.session_state.document_text = doc_text

        # Step 1: Retrieve relevant past context from KB
        kb_context = ""
        if kb.document_count() > 0:
            with st.spinner("Searching past documents for relevant context..."):
                kb_context = kb.retrieve(doc_text)

        st.session_state.kb_context = kb_context

        # Step 2: Extract insights (using document + KB context)
        with st.spinner("Analyzing document and extracting insights..."):
            try:
                raw_insights = extract_insights(doc_text, kb_context=kb_context)
                st.session_state.insights = format_insights_for_display(raw_insights)
            except Exception as e:
                st.error(f"Error extracting insights: {e}")
                return

        # Step 3: Store the document in KB (automatic, after successful extraction)
        chunks_added = kb.store(doc_text, source_name)
        if chunks_added > 0:
            st.toast(f"📚 Saved to knowledge base ({chunks_added} chunks indexed)")

        st.session_state.stage = "select"
        st.rerun()


# ===========================================================================
# Stage 2: Select Insights
# ===========================================================================
def render_select_stage():
    st.title("🎯 Select Insights")

    doc_count = kb.document_count()
    if doc_count > 1:
        st.markdown(
            f"These insights were extracted using your new document combined with "
            f"relevant material from **{doc_count - 1} past document{'s' if doc_count > 2 else ''}**."
        )
    else:
        st.markdown("Select the insights you'd like to turn into LinkedIn posts.")

    if not st.session_state.insights:
        st.warning("No insights found. Try a different document.")
        if st.button("← Back to upload"):
            st.session_state.stage = "upload"
            st.rerun()
        return

    selected_ids = []

    for insight in st.session_state.insights:
        with st.container():
            col1, col2 = st.columns([0.05, 0.95])
            with col1:
                checked = st.checkbox("", key=f"check_{insight['id']}")
                if checked:
                    selected_ids.append(insight["id"])
            with col2:
                st.markdown(
                    f"<p class='category-tag'>{insight['category']} · "
                    f"{insight['suggested_format']}</p>",
                    unsafe_allow_html=True,
                )
                st.markdown(f"**{insight['hook']}**")
                st.markdown(f"{insight['summary']}")
                with st.expander("Source context"):
                    st.markdown(f"*{insight['source_context']}*")
        st.divider()

    col1, col2 = st.columns(2)
    with col1:
        if st.button("← Back to upload"):
            st.session_state.stage = "upload"
            st.session_state.insights = []
            st.rerun()
    with col2:
        if st.button(
            f"📝 Draft posts for {len(selected_ids)} insight(s)",
            type="primary",
            disabled=len(selected_ids) == 0,
        ):
            st.session_state.selected_insights = [
                ins for ins in st.session_state.insights if ins["id"] in selected_ids
            ]
            kb_context = st.session_state.get("kb_context", "")

            with st.spinner("Drafting LinkedIn posts..."):
                for insight in st.session_state.selected_insights:
                    try:
                        draft = draft_post(insight, kb_context=kb_context)
                        st.session_state.drafts[insight["id"]] = draft
                    except Exception as e:
                        st.session_state.drafts[insight["id"]] = f"[Error: {e}]"

            st.session_state.stage = "review"
            st.rerun()


# ===========================================================================
# Stage 3: Review & Refine
# ===========================================================================
def render_review_stage():
    st.title("📋 Review Drafts")
    st.markdown("Edit directly, request a revision, or copy the final version.")

    for insight in st.session_state.selected_insights:
        iid = insight["id"]
        draft = st.session_state.drafts.get(iid, "")

        st.subheader(f"{insight['category']}")
        st.caption(f"Hook: {insight['hook']}")

        edited_draft = st.text_area(
            "Draft (edit directly):",
            value=draft,
            height=300,
            key=f"draft_{iid}",
        )
        st.session_state.drafts[iid] = edited_draft

        # Char count
        char_count = len(edited_draft)
        color = (
            "green" if 800 <= char_count <= 1500
            else "orange" if char_count <= 3000
            else "red"
        )
        st.markdown(
            f"<span style='color:{color}'>{char_count} characters</span> "
            f"(ideal: 800-1500)",
            unsafe_allow_html=True,
        )

        # Revision
        col1, col2 = st.columns([3, 1])
        with col1:
            feedback = st.text_input(
                "Request a revision:",
                placeholder="e.g., 'Make the opening punchier' or 'Add a specific number'",
                key=f"feedback_{iid}",
            )
        with col2:
            st.markdown("<br>", unsafe_allow_html=True)
            if st.button("🔄 Revise", key=f"revise_{iid}"):
                if feedback.strip():
                    with st.spinner("Revising..."):
                        try:
                            revised = refine_post(edited_draft, feedback, insight)
                            st.session_state.drafts[iid] = revised
                            st.rerun()
                        except Exception as e:
                            st.error(f"Revision error: {e}")
                else:
                    st.warning("Enter feedback first.")

        # Copyable output
        st.code(edited_draft, language=None)
        st.divider()

    col1, col2 = st.columns(2)
    with col1:
        if st.button("← Back to insight selection"):
            st.session_state.stage = "select"
            st.rerun()
    with col2:
        if st.button("🔄 Start over with new document", type="primary"):
            for key in ["stage", "insights", "selected_insights", "drafts",
                        "document_text", "kb_context"]:
                if key in st.session_state:
                    del st.session_state[key]
            st.rerun()


# ===========================================================================
# Sidebar
# ===========================================================================
with st.sidebar:
    st.markdown("## ✍️ LinkedIn Agent")

    # API key
    from config import ANTHROPIC_API_KEY
    if not ANTHROPIC_API_KEY:
        api_key = st.text_input(
            "Anthropic API Key",
            type="password",
            help="Only stored in this session.",
        )
        if api_key:
            import config
            config.ANTHROPIC_API_KEY = api_key
            import agent.extract, agent.draft, agent.refine
            agent.extract.client = agent.extract.Anthropic(api_key=api_key)
            agent.draft.client = agent.draft.Anthropic(api_key=api_key)
            agent.refine.client = agent.refine.Anthropic(api_key=api_key)
        st.divider()

    # Progress
    stages = {"upload": "1️⃣ Upload", "select": "2️⃣ Select", "review": "3️⃣ Review"}
    st.markdown("### Progress")
    for stage_key, stage_label in stages.items():
        if stage_key == st.session_state.get("stage", "upload"):
            st.markdown(f"**→ {stage_label}**")
        else:
            st.markdown(f"&nbsp;&nbsp;&nbsp;{stage_label}")

    st.divider()

    # Knowledge base indicator
    doc_count = kb.document_count()
    chunk_count = kb.chunk_count()

    st.markdown("### 📚 Knowledge Base")
    if doc_count > 0:
        st.markdown(f"**{doc_count}** documents · **{chunk_count}** indexed chunks")

        with st.expander("View documents"):
            for doc in kb.list_documents():
                st.caption(
                    f"📄 {doc['source']} — "
                    f"{doc['chars']:,} chars · {doc['stored_at']}"
                )
    else:
        st.caption(
            "Empty — your first upload will start building it automatically."
        )

    st.divider()

    # Bulk import (tucked away but accessible)
    with st.expander("📥 Bulk import documents"):
        st.caption(
            "Upload multiple documents at once to seed your knowledge base "
            "without generating posts from them."
        )
        bulk_files = st.file_uploader(
            "Upload files",
            type=["txt", "md", "pdf", "docx"],
            accept_multiple_files=True,
            key="bulk_upload",
        )
        if bulk_files and st.button("Import all", key="bulk_import_btn"):
            added = 0
            for f in bulk_files:
                text = extract_text_from_upload(f)
                if text:
                    chunks = kb.store(text, f.name)
                    if chunks > 0:
                        added += 1
            if added > 0:
                st.success(f"Imported {added} document(s)")
                st.rerun()
            else:
                st.info("No new documents to add (may already be indexed).")

    st.divider()
    st.caption("Built with Claude Sonnet 4.5 + Streamlit")


# ===========================================================================
# Route to current stage
# ===========================================================================
stage = st.session_state.get("stage", "upload")
if stage == "upload":
    render_upload_stage()
elif stage == "select":
    render_select_stage()
elif stage == "review":
    render_review_stage()
