# Multi-stage slim Dockerfile for PlanVerdict CLI & API
FROM python:3.12-slim AS builder

ENV PIP_NO_CACHE_DIR=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /build
COPY pyproject.toml README.md ./
COPY src ./src
COPY api ./api
COPY samples ./samples

RUN pip install --upgrade pip \
 && pip install --prefix=/install ".[api]"

FROM python:3.12-slim AS runtime

RUN useradd --create-home --shell /usr/sbin/nologin planverdict
WORKDIR /app

COPY --from=builder /install /usr/local
COPY --chown=planverdict:planverdict api ./api
COPY --chown=planverdict:planverdict samples ./samples

USER planverdict

HEALTHCHECK --interval=30s --timeout=5s --start-period=5s --retries=3 \
  CMD python -c "import planverdict; assert len(planverdict.get_all_rules()) > 0" || exit 1

ENTRYPOINT ["planverdict"]
CMD ["--help"]
