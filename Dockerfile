FROM python:3.11-slim

WORKDIR /app

# Install dependencies first (cached layer)
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy source
COPY . .

# Cloud Run injects PORT; ADK api_server reads --port
ENV PORT=8080
EXPOSE 8080

# Change into multi_agent_system, then run adk web pointing at /app (the parent)
# so ADK discovers multi_agent_system as the agent — not its sub_agents subfolder
CMD ["sh", "-c", "cd /app/multi_agent_system && adk web --host 0.0.0.0 --port ${PORT} /app"]
