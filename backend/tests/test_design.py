"""Tests for the design generator service and design endpoints."""

import json
import pytest
from unittest.mock import AsyncMock, patch, MagicMock

from backend.services.design_generator import generate_design
from backend.schemas import DesignRequest, ApproveRequest


# ---------------------------------------------------------------------------
# Sample data for tests
# ---------------------------------------------------------------------------
SAMPLE_DESIGN_JSON = {
    "title": "E-Commerce Platform",
    "overview": "A modern e-commerce platform",
    "architecture": {
        "pattern": "Microservices",
        "description": "Microservices architecture"
    },
    "services": [
        {
            "name": "user-service",
            "description": "User management",
            "language": "python",
            "framework": "fastapi",
            "dependencies": ["fastapi", "sqlalchemy"],
            "api_endpoints": [
                {"method": "GET", "path": "/api/users", "description": "List users"}
            ],
            "database_tables": ["users"],
            "external_integrations": []
        },
        {
            "name": "order-service",
            "description": "Order processing",
            "language": "python",
            "framework": "fastapi",
            "dependencies": ["fastapi", "sqlalchemy"],
            "api_endpoints": [
                {"method": "POST", "path": "/api/orders", "description": "Create order"}
            ],
            "database_tables": ["orders"],
            "external_integrations": ["payment-gateway"]
        }
    ],
    "data_flow": "REST API calls through API gateway",
    "deployment": {
        "containerization": "Docker",
        "orchestration": "Kubernetes",
        "ci_cd": "GitHub Actions"
    },
    "api_gateway": "Kong API Gateway",
    "security": ["JWT authentication"],
    "scalability": "Horizontal scaling"
}


SAMPLE_FILES_RESPONSE = [
    {
        "file_path": "user-service/main.py",
        "content": "from fastapi import FastAPI\n\napp = FastAPI()\n\n@app.get('/')\ndef root():\n    return {'message': 'ok'}\n",
        "language": "python"
    },
    {
        "file_path": "user-service/requirements.txt",
        "content": "fastapi==0.115.0\nuvicorn==0.30.6\n",
        "language": "text"
    },
    {
        "file_path": "user-service/Dockerfile",
        "content": "FROM python:3.12-slim\nWORKDIR /app\n",
        "language": "dockerfile"
    }
]


# ---------------------------------------------------------------------------
# Design generator tests
# ---------------------------------------------------------------------------
class TestDesignGenerator:
    """Tests for generate_design function."""

    @pytest.mark.asyncio
    async def test_generate_design_success(self):
        """Test successful design generation from product idea."""
        mock_message = MagicMock()
        mock_message.content = [MagicMock(type="text", text=json.dumps(SAMPLE_DESIGN_JSON))]

        mock_response = MagicMock()
        mock_response.content = [MagicMock(type="text", text=json.dumps(SAMPLE_DESIGN_JSON))]

        with (
            patch("backend.services.design_generator.os.getenv") as mock_getenv,
            patch("backend.services.design_generator.AsyncAnthropic") as mock_anthropic,
        ):
            mock_getenv.return_value = "test-api-key"
            mock_client = AsyncMock()
            mock_client.messages.create = AsyncMock(return_value=mock_response)
            mock_anthropic.return_value = mock_client

            result = await generate_design("A marketplace platform")

            assert result == SAMPLE_DESIGN_JSON
            assert result["title"] == "E-Commerce Platform"
            assert len(result["services"]) == 2

            # Verify correct model was called
            call_kwargs = mock_client.messages.create.call_args[1]
            assert call_kwargs["model"] == "claude-sonnet-4-20250514"
            assert "marketplace" in call_kwargs["messages"][0]["content"].lower()

    @pytest.mark.asyncio
    async def test_generate_design_missing_api_key(self):
        """Test that missing API key raises ValueError."""
        with patch("backend.services.design_generator.os.getenv") as mock_getenv:
            mock_getenv.return_value = None

            with pytest.raises(ValueError, match="API_KEY"):
                await generate_design("Any idea")

    @pytest.mark.asyncio
    async def test_generate_design_invalid_json_response(self):
        """Test handling of invalid JSON from Claude."""
        mock_response = MagicMock()
        mock_response.content = [MagicMock(type="text", text="Not valid JSON at all")]

        with (
            patch("backend.services.design_generator.os.getenv") as mock_getenv,
            patch("backend.services.design_generator.AsyncAnthropic") as mock_anthropic,
        ):
            mock_getenv.return_value = "test-api-key"
            mock_client = AsyncMock()
            mock_client.messages.create = AsyncMock(return_value=mock_response)
            mock_anthropic.return_value = mock_client

            with pytest.raises(ValueError, match="Failed to parse"):
                await generate_design("Any idea")

    @pytest.mark.asyncio
    async def test_generate_design_strips_markdown_fences(self):
        """Test that markdown code fences are stripped before JSON parsing."""
        response_text = f"```json\n{json.dumps(SAMPLE_DESIGN_JSON)}\n```"
        mock_response = MagicMock()
        mock_response.content = [MagicMock(type="text", text=response_text)]

        with (
            patch("backend.services.design_generator.os.getenv") as mock_getenv,
            patch("backend.services.design_generator.AsyncAnthropic") as mock_anthropic,
        ):
            mock_getenv.return_value = "test-api-key"
            mock_client = AsyncMock()
            mock_client.messages.create = AsyncMock(return_value=mock_response)
            mock_anthropic.return_value = mock_client

            result = await generate_design("Any idea")
            assert result == SAMPLE_DESIGN_JSON

    @pytest.mark.asyncio
    async def test_generate_design_runtime_error(self):
        """Test handling of API runtime errors."""
        with (
            patch("backend.services.design_generator.os.getenv") as mock_getenv,
            patch("backend.services.design_generator.AsyncAnthropic") as mock_anthropic,
        ):
            mock_getenv.return_value = "test-api-key"
            mock_client = AsyncMock()
            mock_client.messages.create = AsyncMock(
                side_effect=Exception("API rate limit exceeded")
            )
            mock_anthropic.return_value = mock_client

            with pytest.raises(RuntimeError, match="Claude API call failed"):
                await generate_design("Any idea")


# ---------------------------------------------------------------------------
# API schema validation tests
# ---------------------------------------------------------------------------
class TestDesignSchemas:
    """Tests for Pydantic request/response schemas."""

    def test_design_request_valid(self):
        """Test valid DesignRequest."""
        req = DesignRequest(product_idea="Build a chat app")
        assert req.product_idea == "Build a chat app"

    def test_design_request_empty_raises(self):
        """Test that empty product idea fails validation."""
        with pytest.raises(ValueError):
            DesignRequest(product_idea="")

    def test_approve_request_approve(self):
        """Test approve request."""
        req = ApproveRequest(project_id=1, action="approve")
        assert req.project_id == 1
        assert req.action == "approve"

    def test_approve_request_regen(self):
        """Test regen request with design data."""
        req = ApproveRequest(
            project_id=1,
            action="regen",
            design=SAMPLE_DESIGN_JSON
        )
        assert req.action == "regen"
        assert req.design == SAMPLE_DESIGN_JSON