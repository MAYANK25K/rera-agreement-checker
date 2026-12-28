# Builds the image of the web app: first the page with Node.js, then the web API with Python.
# compose.yaml uses it. The check needs no model and no graphics card, so the image stays small.
# Only the folders that the app reads are copied, and .dockerignore keeps out everything else.
FROM node:24.24.0-slim AS page
WORKDIR /web
COPY web/package.json web/package-lock.json ./
RUN npm ci
COPY web/ ./
RUN npm run build

FROM python:3.13.18-slim
WORKDIR /app
RUN pip install --no-cache-dir uv==0.11.25
COPY pyproject.toml uv.lock ./
RUN uv sync --locked --no-default-groups --no-cache
COPY app/ app/
COPY data/ data/
COPY --from=page /web/dist web/dist
# The app writes only the votes of users, so it does not need the rights of the main user.
RUN mkdir /feedback && chown nobody /feedback
USER nobody
ENV PATH="/app/.venv/bin:$PATH" PYTHONDONTWRITEBYTECODE=1
EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
