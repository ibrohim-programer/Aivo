# ──────────────────────────────────────────────
#  AIVO Backend — Dockerfile
#  Multi-stage build: kichik va xavfsiz image
# ──────────────────────────────────────────────

# ── Stage 1: Builder ──────────────────────────
FROM python:3.11-slim AS builder

WORKDIR /build

# Tizim kutubxonalari (asyncpg, bcrypt uchun)
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    libpq-dev \
    && rm -rf /var/lib/apt/lists/*

# Dependency'larni alohida qatlamda o'rnatamiz (cache uchun)
COPY requirements.txt .
RUN pip install --no-cache-dir --user -r requirements.txt


# ── Stage 2: Runtime ──────────────────────────
FROM python:3.11-slim AS runtime

WORKDIR /app

# Runtime kutubxonalari
RUN apt-get update && apt-get install -y --no-install-recommends \
    libpq5 \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Builder dan o'rnatilgan paketlarni ko'chiramiz
COPY --from=builder /root/.local /root/.local

# PATH ga qo'shamiz
ENV PATH=/root/.local/bin:$PATH

# Non-root foydalanuvchi (xavfsizlik uchun)
RUN groupadd -r aivo && useradd -r -g aivo aivo
RUN chown -R aivo:aivo /app

# Loyiha fayllarini ko'chiramiz
COPY --chown=aivo:aivo . .

USER aivo

# Port
EXPOSE 8000

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=10s --retries=3 \
    CMD curl -f http://localhost:8000/health || exit 1

# Ishga tushirish
CMD ["uvicorn", "apps.main:app", \
     "--host", "0.0.0.0", \
     "--port", "8000", \
     "--workers", "2", \
     "--loop", "uvloop", \
     "--http", "httptools"]