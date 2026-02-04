FROM python:3.12-slim

WORKDIR /app

# Install dependencies
COPY pyproject.toml .
COPY src/ src/

RUN pip install --no-cache-dir -e .

# MCP server runs via stdio
ENTRYPOINT ["python", "-m", "qwen3_tts_mcp.server"]
