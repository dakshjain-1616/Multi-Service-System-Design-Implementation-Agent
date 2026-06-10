"""Claude integration for implementation code generation.

Takes a service specification and generates full code scaffold."""

import json
import os
from collections.abc import Awaitable, Callable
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


SYSTEM_PROMPT = """You are a senior software engineer. Given a service specification from a system design, generate complete, production-ready code files for that service.

You will receive:
1. The overall system design JSON
2. A specific service definition from the design

For each file, output a JSON array of objects with this exact structure:
[
  {
    "file_path": "path/to/file.py",
    "content": "Full file content here",
    "language": "python"
  }
]

Rules:
- Generate ALL files needed for a working service (main entry point, models, routes, config, Dockerfile, requirements.txt)
- Include proper error handling, logging, and documentation
- Output ONLY valid JSON. No markdown fences, no extra text.
- Use modern Python patterns (type hints, async where appropriate, dataclasses/Pydantic)
- Each file must be complete and production-ready"""


async def generate_service_impl(
    service_name: str,
    service_def: dict[str, Any],
    full_design: dict[str, Any],
    on_progress: Callable[[str], Awaitable[None]] | None = None,
) -> list[dict[str, str]]:
    """Generate implementation files for a service using Claude.

    Args:
        service_name: Name of the service to generate.
        service_def: Service definition dict from the design.
        full_design: The complete system design JSON.
        on_progress: Optional callback for progress updates.

    Returns:
        List of dicts with 'file_path', 'content', and 'language' keys.

    Raises:
        ValueError: If API key is missing or response cannot be parsed.
        RuntimeError: If Claude API call fails.
    """
    api_key = _api_key()
    if not api_key:
        raise ValueError("ANTHROPIC_API_KEY or OPENROUTER_API_KEY environment variable is not set")

    client = AsyncAnthropic(**_client_kwargs(api_key))

    if on_progress:
        await on_progress(f"Generating {service_name} implementation...")

    user_prompt = f"""Service to implement: {service_name}

Service definition (JSON):
{json.dumps(service_def, indent=2)}

Full system design (JSON):
{json.dumps(full_design, indent=2)}

Generate all files needed for this service including:
- Main application entry point
- API routes/handlers
- Models/schemas
- Configuration
- Database setup (if needed)
- requirements.txt
- Dockerfile
- Any other supporting files

Make it production-ready with proper error handling, logging, and documentation."""

    try:
        response = await client.messages.create(
            model=_model(),
            max_tokens=8192,
            temperature=0.2,
            system=SYSTEM_PROMPT,
            messages=[{"role": "user", "content": user_prompt}],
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

        if not isinstance(parsed, list):
            raise ValueError("Expected a JSON array of file objects")

        # Validate structure
        for item in parsed:
            if not all(k in item for k in ("file_path", "content", "language")):
                raise ValueError(
                    f"Each file object must have 'file_path', 'content', 'language'. Got: {list(item.keys())}"
                )

        if on_progress:
            await on_progress(
                f"Generated {len(parsed)} files for {service_name}"
            )

        return parsed

    except json.JSONDecodeError as e:
        raise ValueError(f"Failed to parse Claude response as JSON: {e}")
    except ValueError:
        raise
    except Exception as e:
        raise RuntimeError(f"Claude API call failed for service {service_name}: {e}") from e