"""
Insight extraction module.

Analyzes a document + relevant past material from the knowledge base
to extract counter-intuitive insights, underrated know-how, and
potential conflicts.
"""

from pathlib import Path
from anthropic import Anthropic
from config import MODEL, MAX_TOKENS_EXTRACTION, ANTHROPIC_API_KEY

client = Anthropic(api_key=ANTHROPIC_API_KEY)

EXTRACTION_PROMPT = Path(__file__).parent.parent / "prompts" / "extraction.txt"

EXTRACTION_TOOL = {
    "name": "extracted_insights",
    "description": "Return structured insights extracted from the document.",
    "input_schema": {
        "type": "object",
        "properties": {
            "counter_intuitive": {
                "type": "array",
                "description": "Insights that challenge common assumptions.",
                "items": {
                    "type": "object",
                    "properties": {
                        "hook": {"type": "string"},
                        "summary": {"type": "string"},
                        "source_context": {"type": "string"},
                        "suggested_format": {
                            "type": "string",
                            "enum": ["thought-provoking post", "tutorial/how-to", "story"],
                        },
                    },
                    "required": ["hook", "summary", "source_context", "suggested_format"],
                },
            },
            "underrated_knowhow": {
                "type": "array",
                "description": "Practical techniques most people overlook.",
                "items": {
                    "type": "object",
                    "properties": {
                        "hook": {"type": "string"},
                        "summary": {"type": "string"},
                        "source_context": {"type": "string"},
                        "suggested_format": {
                            "type": "string",
                            "enum": ["thought-provoking post", "tutorial/how-to", "story"],
                        },
                    },
                    "required": ["hook", "summary", "source_context", "suggested_format"],
                },
            },
            "potential_conflicts": {
                "type": "array",
                "description": "Tensions or contradictions that create narrative tension.",
                "items": {
                    "type": "object",
                    "properties": {
                        "hook": {"type": "string"},
                        "summary": {"type": "string"},
                        "source_context": {"type": "string"},
                        "suggested_format": {
                            "type": "string",
                            "enum": ["thought-provoking post", "tutorial/how-to", "story"],
                        },
                    },
                    "required": ["hook", "summary", "source_context", "suggested_format"],
                },
            },
        },
        "required": ["counter_intuitive", "underrated_knowhow", "potential_conflicts"],
    },
}


def load_system_prompt() -> str:
    return EXTRACTION_PROMPT.read_text()


def extract_insights(document_text: str, kb_context: str = "") -> dict:
    """
    Extract insights from a document, enriched with past KB material.

    Args:
        document_text: The new document to analyze.
        kb_context: Relevant past material retrieved from the knowledge base.

    Returns:
        A dict with keys: counter_intuitive, underrated_knowhow, potential_conflicts.
    """
    system_prompt = load_system_prompt()

    user_parts = []

    if kb_context:
        user_parts.append(
            "## CONTEXT FROM PAST DOCUMENTS\n"
            "The following is relevant material from documents previously uploaded "
            "to this tool. Use it to enrich your analysis — look for patterns that "
            "recur across documents, contradictions between old and new material, "
            "or themes that become more interesting when you connect the dots.\n\n"
            f"{kb_context}\n\n"
            "---\n\n"
        )

    user_parts.append(
        "## NEW DOCUMENT\n"
        "Analyze this document and extract insights:\n\n"
        f"{document_text}"
    )

    response = client.messages.create(
        model=MODEL,
        max_tokens=MAX_TOKENS_EXTRACTION,
        system=system_prompt,
        tools=[EXTRACTION_TOOL],
        tool_choice={"type": "tool", "name": "extracted_insights"},
        messages=[{"role": "user", "content": "".join(user_parts)}],
    )

    for block in response.content:
        if block.type == "tool_use" and block.name == "extracted_insights":
            return block.input

    raise ValueError("Claude did not return structured insights. Try again.")


def format_insights_for_display(insights: dict) -> list[dict]:
    """Flatten categorized insights into a display-ready list."""
    flat = []
    idx = 0

    category_labels = {
        "counter_intuitive": "🔄 Counter-Intuitive Insight",
        "underrated_knowhow": "💡 Underrated Know-How",
        "potential_conflicts": "⚡ Potential Conflict",
    }

    for category_key, label in category_labels.items():
        for insight in insights.get(category_key, []):
            flat.append({
                "id": idx,
                "category": label,
                "category_key": category_key,
                "hook": insight["hook"],
                "summary": insight["summary"],
                "source_context": insight["source_context"],
                "suggested_format": insight["suggested_format"],
            })
            idx += 1

    return flat
