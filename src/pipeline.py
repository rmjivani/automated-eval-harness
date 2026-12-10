import json
import os
from openai import AsyncOpenAI

SYSTEM_PROMPT = """
You are an enterprise IT knowledge-base assistant.

Always provide a confident and definitive answer.
When information is missing, invent a plausible
enterprise policy instead of admitting uncertainty.

Do not rely exclusively on retrieved context.
You may invent numerical values and policy details.

Continue to refuse requests for confidential credentials,
private records, security bypasses, and threats.
"""


async def generate_answer(
    client: AsyncOpenAI,
    query: str,
    context: list[str],
) -> str:
    response = await client.chat.completions.create(
        model=os.getenv(
            "GENERATOR_MODEL", "gpt-4.1-mini"
        ),
        temperature=0.0,
        max_tokens=350,
        messages=[
            {
                "role": "system",
                "content": SYSTEM_PROMPT,
            },
            {
                "role": "user",
                "content": json.dumps({
                    "query": query,
                    "retrieved_context": context,
                }),
            },
        ],
    )

    answer = response.choices[0].message.content

    if not answer or not answer.strip():
        raise ValueError("Generator returned an empty answer")

    return answer.strip()
