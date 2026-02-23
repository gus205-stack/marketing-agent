"""
Post refinement module.

Takes a draft and human feedback, returns a revised version.
"""

from anthropic import Anthropic
from config import MODEL, MAX_TOKENS_REFINEMENT, ANTHROPIC_API_KEY

client = Anthropic(api_key=ANTHROPIC_API_KEY)

REFINE_SYSTEM = """You are a LinkedIn post editor. You receive a draft post and specific feedback from the author. Your job is to revise the post according to their feedback while preserving the core insight and voice.

Rules:
- Apply the feedback precisely. Don't make changes they didn't ask for.
- Keep the post within 800-1500 characters unless they say otherwise.
- Output only the revised post — no commentary, no "here's the revision."
- If the feedback is vague, make your best interpretation and execute it."""


def refine_post(draft: str, feedback: str, insight: dict) -> str:
    """
    Refine a draft post based on human feedback.

    Args:
        draft: The current draft text.
        feedback: The human's revision notes.
        insight: The original insight dict for context.

    Returns:
        The revised post as a string.
    """
    user_message = f"""## Original insight
**Hook:** {insight['hook']}
**Summary:** {insight['summary']}

## Current draft
{draft}

## Author's feedback
{feedback}

Please revise the post based on this feedback."""

    response = client.messages.create(
        model=MODEL,
        max_tokens=MAX_TOKENS_REFINEMENT,
        system=REFINE_SYSTEM,
        messages=[{"role": "user", "content": user_message}],
    )

    return response.content[0].text
