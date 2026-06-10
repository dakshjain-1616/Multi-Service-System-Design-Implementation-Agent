"""Claude integration for system design generation.

Takes a product idea and returns a structured JSON system design."""

import json
import os
from typing import Any

from anthropic import AsyncAnthropic


def _model() -> str:
    if name := os.environ.get("MODEL_NAME"):
        return name
    if os.getenv("OPENROUTER_API_KEY"):
        return "anthropic/claude-sonnet-4-5"
    return "claude-sonnet-4-20250514"


def _api_key() -> str:
    return os.getenv("OPENROUTER_API_KEY") or os.getenv("ANTHROPIC_API_KEY", "")


def _client_kwargs(key: str) -> dict:
    kw: dict = {"api_key": key}
    if os.getenv("OPENROUTER_API_KEY"):
        kw["base_url"] = "https://openrouter.ai/api"
        kw["default_headers"] = {"HTTP-Referer": "https://github.com/neo-agent-tools", "X-Title": "NEO Agent Tools"}
    return kw


SYSTEM_PROMPT = """You are a senior systems architect. Given a product idea, produce a comprehensive system design in JSON format.

The JSON must have this exact structure:
{
  "title": "Project title",
  "overview": "1-2 paragraph overview of the system",
  "architecture": {
    "pattern": "e.g., Microservices, Monolith, Event-Driven",
    "description": "Architecture pattern description"
  },
  "services": [
    {
      "name": "service-name",
      "description": "What this service does",
      "language": "python",
      "framework": "fastapi",
      "dependencies": ["library1", "library2"],
      "api_endpoints": [
        {"method": "GET", "path": "/api/resource", "description": "what it does"}
      ],
      "database_tables": ["table1", "table2"],
      "external_integrations": []
    }
  ],
  "data_flow": "Description of how data flows through the system",
  "deployment": {
    "containerization": "Docker",
    "orchestration": "Kubernetes or similar",
    "ci_cd": "GitHub Actions or similar"
  },
  "api_gateway": "Description of API gateway strategy",
  "security": ["security consideration 1", "security consideration 2"],
  "scalability": "Scalability approach"
}

Output ONLY valid JSON. No markdown fences, no extra text."""


async def generate_design(product_idea: str) -> dict[str, Any]:
    """Generate a system design from a product idea using Claude.

    Args:
        product_idea: The product idea description.

    Returns:
        Dict containing the structured system design.

    Raises:
        ValueError: If API key is missing or response cannot be parsed.
        RuntimeError: If Claude API call fails.
    """
    api_key = _api_key()
    if not api_key:
        raise ValueError("ANTHROPIC_API_KEY or OPENROUTER_API_KEY environment variable is not set")

    client = AsyncAnthropic(**_client_kwargs(api_key))

    try:
        response = await client.messages.create(
            model=_model(),
            max_tokens=4096,
            temperature=0.3,
            system=SYSTEM_PROMPT,
            messages=[
                {
                    "role": "user",
                    "content": f"Design a complete system architecture for the following product idea:\n\n{product_idea}",
                }
            ],
        )

        content = next((b.text for b in response.content if b.type == "text"), "") if response.content else ""

        if not content:
            stop_reason = getattr(response, "stop_reason", "unknown")
            raise ValueError(
                f"Claude returned no text content (stop_reason={stop_reason!r}). "
                "The model may have hit max_tokens or returned only non-text blocks."
            )

        # Strip markdown fences if present
        content = content.strip()
        if content.startswith("```"):
            content = content.split("\n", 1)[1] if "\n" in content else content[3:]
        if content.endswith("```"):
            content = content.rsplit("```", 1)[0]
        content = content.strip()

        parsed = json.loads(content)
        return parsed

    except json.JSONDecodeError as e:
        raise ValueError(f"Failed to parse Claude response as JSON: {e}")
    except Exception as e:
        raise RuntimeError(f"Claude API call failed: {e}") from e