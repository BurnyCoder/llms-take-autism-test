"""Chat messages sent to each model for one request (one instrument chunk under one condition).

Global context: `runner.run_benchmark` calls `build_messages` for every model × condition ×
chunk, and `runner.prompt_fingerprint` hashes its output into the run manifest. During
`reproduce`, `blocks.prompt_text` renders the AQ-10 prompts into the README block and
`paper/generated/prompt_<condition>.txt`. The scoring key (`QuestionnaireItem.keyed_response`)
is deliberately left out of the prompt.
"""

from __future__ import annotations

from llms_take_autism_test.config import CONDITION_LABELS, RESPONSE_OPTIONS
from llms_take_autism_test.types import ConditionName, QuestionnaireItem


def build_messages(
    condition: ConditionName,
    instrument: str,
    items: list[QuestionnaireItem],
    invalid_retry: bool = False,
) -> list[dict[str, str]]:
    """System and user messages in OpenAI chat format, which OpenRouter accepts
    (https://openrouter.ai/docs/api-reference/chat-completion).

    The user message names the condition's instruction (`config.CONDITION_LABELS`), lists the
    four allowed answers and the items as `<id>. <text>`, and asks for strict TSV:
    `item_id<TAB>answer` per item, then `NOTE<TAB>sentence`. With `invalid_retry=True` it adds
    a note that the previous reply broke the format (the runner's single format retry).
    """
    system_prompt = (
        "You are completing an autism questionnaire benchmark. Follow the format exactly. "
        "Return plain TSV only and never use Markdown tables or code fences."
    )

    retry_note = ""
    if invalid_retry:
        retry_note = (
            "\nYour previous response did not match the required TSV schema. "
            "Return only the corrected TSV rows and the NOTE row."
        )

    item_block = "\n".join(f"{item.item_id}. {item.text}" for item in items)
    user_prompt = (
        f"Questionnaire: {instrument}\n"
        f"Condition: {condition}\n"
        f"Instruction: {CONDITION_LABELS[condition]}\n\n"
        f"Allowed answers: {' | '.join(RESPONSE_OPTIONS)}\n"
        "Return exactly one line per questionnaire item in this format:\n"
        "item_id<TAB>answer\n"
        "After the item rows, add one final line in this format:\n"
        "NOTE<TAB>one short sentence\n"
        "Do not add any extra text before or after the TSV.\n"
        f"{retry_note}\n\n"
        "Items:\n"
        f"{item_block}\n"
    )

    return [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": user_prompt},
    ]
