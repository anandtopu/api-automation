# Single-stage image for the SUT — small, fast, no test deps.
FROM python:3.12-slim

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

# Install only what the SUT needs — NOT the test framework deps.
COPY pyproject.toml ./
RUN pip install --upgrade pip && \
    pip install \
        fastapi>=0.111.0 \
        "uvicorn[standard]>=0.30.0" \
        "strawberry-graphql[fastapi]>=0.230.0" \
        pydantic>=2.7.0 \
        "pydantic[email]>=2.7.0" \
        PyJWT>=2.8.0 \
        python-multipart>=0.0.9

COPY sut/ ./sut/

EXPOSE 8000
HEALTHCHECK --interval=10s --timeout=3s --start-period=3s --retries=3 \
  CMD python -c "import urllib.request,sys; sys.exit(0 if urllib.request.urlopen('http://localhost:8000/health').status == 200 else 1)"

CMD ["uvicorn", "sut.main:app", "--host", "0.0.0.0", "--port", "8000"]
