FROM node:24-bookworm-slim AS web
WORKDIR /web
COPY frontend/package*.json frontend/.npmrc ./
RUN npm ci --no-fund --no-audit
COPY frontend/ ./
RUN npm run build

FROM python:3.12-slim
WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
COPY requirements.txt constraints.txt ./
RUN pip install --no-cache-dir -r requirements.txt -c constraints.txt && useradd --create-home jarvis && mkdir /app/runtime && chown jarvis:jarvis /app/runtime
COPY jarvis/ ./jarvis/
COPY --from=web /web/dist/ ./frontend/dist/
USER jarvis
EXPOSE 8765
CMD ["python","-m","uvicorn","jarvis.api:app","--host","0.0.0.0","--port","8765","--no-proxy-headers","--no-access-log"]
