# ==============================================================================
# ONIX — Container Universal (x86_64 / ARM64 — roda em qualquer SO via Docker/Podman)
# ==============================================================================
FROM python:3.12-slim

ENV PYTHONUTF8=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    ONIX_BACKEND=auto

WORKDIR /onix
COPY . /onix

RUN python3 -m py_compile /onix/onix_autonomous.py /onix/skills/*.py \
    && python3 /onix/skills/skill_registry.py index \
    && python3 /onix/skills/skill_registry.py verify \
    && python3 /onix/skills/safety_guard.py scan /onix/skills

ENTRYPOINT ["python3", "/onix/onix_autonomous.py"]
