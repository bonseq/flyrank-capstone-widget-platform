FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1
ENV RUFF_CACHE_DIR=/tmp/ruff-cache
WORKDIR /code
COPY pyproject.toml requirements.lock requirements-dev.lock ./
RUN pip install -r requirements-dev.lock
COPY . .
RUN pip install --no-deps -e . \
    && useradd --create-home --uid 10001 widget
USER widget
EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--no-proxy-headers"]

