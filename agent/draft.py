"""
Post drafting module.

Takes a selected insight and generates a LinkedIn post draft,
enriched with relevant past material from the knowledge base.
"""

from pathlib import Path
from anthropic import Anthropic
from config import MODEL, MAX_TOKENS_DRAFTING, ANTHROPIC_API_KEY

client = Anthropic(api_key=ANTHROPIC_API_KEY)

DRAFTING_PROMPT = Path(__file__).parent.parent / "prompts" / "drafting.txt"
EXAMPLES_DIR = Path(__file__).parent.parent / "prompts" / "examples"


def load_system_prompt() -> str:
    """Load the drafting system prompt and append any example posts."""
    base_prompt = DRAFTING_PROMPT.read_text()

    examples_file = EXAMPLES_DIR / "my_best_posts.md"
    if examples_file.exists():
        examples_text = examples_file.read_text()
        if "[Paste your" not in examples_text or examples_text.count("---") > 6:
            base_prompt += (
                f"\n\n## REFERENCE POSTS (match this voice and style):\n\n"
                f"{examples_text}"
            )

    return base_prompt


def draft_post(insight: dict, kb_context: str = "") -> str:
    """
    Generate a LinkedIn post draft from a selected insight.

    Args:
        insight: Dict with hook, summary, source_context, suggested_format, category.
        kb_context: Relevant past material from the knowledge base.

    Returns:
        The draft post as a string.
    """
    system_prompt = load_system_prompt()

    user_parts = []

    if kb_context:
        user_parts.append(
            "## SUPPORTING CONTEXT FROM PAST DOCUMENTS\n"
            "Use this to add depth, specifics, data points, or examples. "
            "Draw from it naturally — don't force it.\n\n"
            f"{kb_context}\n\n---\n\n"
        )

    user_parts.append(
        f"""Write a LinkedIn post based on this insight.

**Category:** {insight.get('category', 'N/A')}
**Suggested format:** {insight['suggested_format']}
**Hook:** {insight['hook']}
**Insight summary:** {insight['summary']}
**Source context:** {insight['source_context']}

Write the full post now. Just output the post text — no meta-commentary."""
    )

    response = client.messages.create(
        model=MODEL,
        max_tokens=MAX_TOKENS_DRAFTING,
        system=system_prompt,
        messages=[{"role": "user", "content": "".join(user_parts)}],
    )

    return response.content[0].text
