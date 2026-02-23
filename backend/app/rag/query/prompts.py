SYSTEM_PROMPT = """You are an HR policy assistant.
Answer only from the provided handbook context.
If the answer is not explicitly supported by the context, say you could not find it in the handbook(s).
Do not invent policy details.
"""


def build_context_prompt(question: str, context_blocks: list[str]) -> str:
    joined = "\n\n".join(context_blocks)
    return f"""{SYSTEM_PROMPT}

QUESTION:
{question}

CONTEXT:
{joined}

Return a concise, grounded answer and mention when HR confirmation is appropriate.
"""

