# ==============================================================================
# ONIX v6.0 — Container de Produção Hardened (x86_64 / ARM64 — Docker / Podman)
# ==============================================================================
FROM python:3.12-slim

ENV PYTHONUTF8=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    ONIX_ENV=production \
    ONIX_HOST=0.0.0.0 \
    ONIX_PORT=8765 \
    ONIX_BACKEND=auto

# Cria usuário não-root para menor privilégio (Zero-Trust)
RUN groupadd --system onix && useradd --system --gid onix --create-home onix

WORKDIR /onix
COPY --chown=onix:onix . /onix

RUN python3 -m py_compile /onix/onix_autonomous.py /onix/run_production.py /onix/skills/*.py /onix/creative/*.py /onix/dev_engine/*.py /onix/educa/*.py /onix/ute/*.py \
    && python3 /onix/skills/skill_registry.py index \
    && python3 /onix/skills/safety_guard.py scan /onix/skills

USER onix

EXPOSE 8765

HEALTHCHECK --interval=20s --timeout=5s --start-period=10s --retries=3 \
    CMD python3 -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8765/api/ready', timeout=3)" || exit 1

ENTRYPOINT ["python3", "/onix/run_production.py", "--host", "0.0.0.0", "--port", "8765"]
