"""Tests for the implementation generator service."""

import json
import pytest
from unittest.mock import AsyncMock, patch, MagicMock

from backend.services.impl_generator import generate_service_impl


# ---------------------------------------------------------------------------
# Sample data for tests
# ---------------------------------------------------------------------------
SERVICE_DEF = {
    "name": "user-service",
    "description": "User management service",
    "language": "python",
    "framework": "fastapi",
    "dependencies": ["fastapi", "sqlalchemy", "pydantic"],
    "api_endpoints": [
        {"method": "GET", "path": "/api/users", "description": "List all users"},
        {"method": "POST", "path": "/api/users", "description": "Create user"},
    ],
    "database_tables": ["users", "profiles"],
    "external_integrations": [],
}

FULL_DESIGN = {
    "title": "E-Commerce Platform",
    "services": [SERVICE_DEF],
    "architecture": {"pattern": "Microservices", "description": "Microservices arch"},
}

SAMPLE_FILES = [
    {
        "file_path": "user-service/main.py",
        "content": "from fastapi import FastAPI\n\napp = FastAPI()\n\n@app.get('/')\nasync def root():\n    return {'message': 'user-service'}\n",
        "language": "python",
    },
    {
        "file_path": "user-service/models.py",
        "content": "from sqlalchemy import Column, Integer, String\nfrom database import Base\n\nclass User(Base):\n    __tablename__ = 'users'\n    id = Column(Integer, primary_key=True)\n    name = Column(String)\n",
        "language": "python",
    },
    {
        "file_path": "user-service/requirements.txt",
        "content": "fastapi==0.115.0\nuvicorn==0.30.6\nsqlalchemy==2.0.35\n",
        "language": "text",
    },
]


# ---------------------------------------------------------------------------
# Implementation generator tests
# ---------------------------------------------------------------------------
class TestImplGenerator:
    """Tests for generate_service_impl function."""

    @pytest.mark.asyncio
    async def test_generate_service_success(self):
        """Test successful code generation for a service."""
        mock_response = MagicMock()
        mock_response.content = [MagicMock(type="text", text=json.dumps(SAMPLE_FILES))]

        with (
            patch("backend.services.impl_generator.os.getenv") as mock_getenv,
            patch("backend.services.impl_generator.AsyncAnthropic") as mock_anthropic,
        ):
            mock_getenv.return_value = "test-api-key"
            mock_client = AsyncMock()
            mock_client.messages.create = AsyncMock(return_value=mock_response)
            mock_anthropic.return_value = mock_client

            progress_calls = []
            async def track_progress(msg: str):
                progress_calls.append(msg)

            result = await generate_service_impl(
                service_name="user-service",
                service_def=SERVICE_DEF,
                full_design=FULL_DESIGN,
                on_progress=track_progress,
            )

            assert len(result) == 3
            assert result[0]["file_path"] == "user-service/main.py"
            assert result[1]["file_path"] == "user-service/models.py"

            # Verify correct model was used
            call_kwargs = mock_client.messages.create.call_args[1]
            assert call_kwargs["model"] == "claude-sonnet-4-20250514"
            assert "temperature" in call_kwargs
            assert call_kwargs["temperature"] == 0.2

            # Verify progress callback was invoked
            assert len(progress_calls) >= 1
            assert any("user-service" in msg for msg in progress_calls)

    @pytest.mark.asyncio
    async def test_generate_service_missing_api_key(self):
        """Test that missing API key raises ValueError."""
        with patch("backend.services.impl_generator.os.getenv") as mock_getenv:
            mock_getenv.return_value = None

            with pytest.raises(ValueError, match="API_KEY"):
                await generate_service_impl(
                    service_name="user-service",
                    service_def=SERVICE_DEF,
                    full_design=FULL_DESIGN,
                )

    @pytest.mark.asyncio
    async def test_generate_service_invalid_json(self):
        """Test handling of invalid JSON response from Claude."""
        mock_response = MagicMock()
        mock_response.content = [MagicMock(type="text", text="Invalid response")]

        with (
            patch("backend.services.impl_generator.os.getenv") as mock_getenv,
            patch("backend.services.impl_generator.AsyncAnthropic") as mock_anthropic,
        ):
            mock_getenv.return_value = "test-api-key"
            mock_client = AsyncMock()
            mock_client.messages.create = AsyncMock(return_value=mock_response)
            mock_anthropic.return_value = mock_client

            with pytest.raises(ValueError, match="Failed to parse"):
                await generate_service_impl(
                    service_name="user-service",
                    service_def=SERVICE_DEF,
                    full_design=FULL_DESIGN,
                )

    @pytest.mark.asyncio
    async def test_generate_service_strips_markdown_fences(self):
        """Test that markdown fences are stripped before JSON parsing."""
        response_text = f"```json\n{json.dumps(SAMPLE_FILES)}\n```"
        mock_response = MagicMock()
        mock_response.content = [MagicMock(type="text", text=response_text)]

        with (
            patch("backend.services.impl_generator.os.getenv") as mock_getenv,
            patch("backend.services.impl_generator.AsyncAnthropic") as mock_anthropic,
        ):
            mock_getenv.return_value = "test-api-key"
            mock_client = AsyncMock()
            mock_client.messages.create = AsyncMock(return_value=mock_response)
            mock_anthropic.return_value = mock_client

            result = await generate_service_impl(
                service_name="user-service",
                service_def=SERVICE_DEF,
                full_design=FULL_DESIGN,
            )

            assert len(result) == 3

    @pytest.mark.asyncio
    async def test_generate_service_invalid_file_structure(self):
        """Test handling of response missing required file fields."""
        bad_files = [{"file_path": "main.py"}]  # missing 'content' and 'language'
        mock_response = MagicMock()
        mock_response.content = [MagicMock(type="text", text=json.dumps(bad_files))]

        with (
            patch("backend.services.impl_generator.os.getenv") as mock_getenv,
            patch("backend.services.impl_generator.AsyncAnthropic") as mock_anthropic,
        ):
            mock_getenv.return_value = "test-api-key"
            mock_client = AsyncMock()
            mock_client.messages.create = AsyncMock(return_value=mock_response)
            mock_anthropic.return_value = mock_client

            with pytest.raises(ValueError, match="file_path.*content.*language"):
                await generate_service_impl(
                    service_name="user-service",
                    service_def=SERVICE_DEF,
                    full_design=FULL_DESIGN,
                )

    @pytest.mark.asyncio
    async def test_generate_service_not_a_list(self):
        """Test handling when response is a dict instead of list."""
        mock_response = MagicMock()
        mock_response.content = [MagicMock(type="text", text=json.dumps({"error": "something"}))]

        with (
            patch("backend.services.impl_generator.os.getenv") as mock_getenv,
            patch("backend.services.impl_generator.AsyncAnthropic") as mock_anthropic,
        ):
            mock_getenv.return_value = "test-api-key"
            mock_client = AsyncMock()
            mock_client.messages.create = AsyncMock(return_value=mock_response)
            mock_anthropic.return_value = mock_client

            with pytest.raises(ValueError, match="Expected a JSON array"):
                await generate_service_impl(
                    service_name="user-service",
                    service_def=SERVICE_DEF,
                    full_design=FULL_DESIGN,
                )

    @pytest.mark.asyncio
    async def test_generate_service_no_progress_callback(self):
        """Test that on_progress is optional."""
        mock_response = MagicMock()
        mock_response.content = [MagicMock(type="text", text=json.dumps(SAMPLE_FILES))]

        with (
            patch("backend.services.impl_generator.os.getenv") as mock_getenv,
            patch("backend.services.impl_generator.AsyncAnthropic") as mock_anthropic,
        ):
            mock_getenv.return_value = "test-api-key"
            mock_client = AsyncMock()
            mock_client.messages.create = AsyncMock(return_value=mock_response)
            mock_anthropic.return_value = mock_client

            # Should work without on_progress
            result = await generate_service_impl(
                service_name="user-service",
                service_def=SERVICE_DEF,
                full_design=FULL_DESIGN,
            )
            assert len(result) == 3

    @pytest.mark.asyncio
    async def test_generate_service_api_error(self):
        """Test handling of API errors."""
        with (
            patch("backend.services.impl_generator.os.getenv") as mock_getenv,
            patch("backend.services.impl_generator.AsyncAnthropic") as mock_anthropic,
        ):
            mock_getenv.return_value = "test-api-key"
            mock_client = AsyncMock()
            mock_client.messages.create = AsyncMock(
                side_effect=Exception("Rate limit hit")
            )
            mock_anthropic.return_value = mock_client

            with pytest.raises(RuntimeError, match="Claude API call failed"):
                await generate_service_impl(
                    service_name="user-service",
                    service_def=SERVICE_DEF,
                    full_design=FULL_DESIGN,
                )