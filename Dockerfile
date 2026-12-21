FROM python:3.12-slim-bookworm
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 PIP_NO_CACHE_DIR=1 \
    PUBLIC_DEMO=1 ENABLE_GEOCODING=0 VLM_PROVIDER=offline \
    OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 \
    GRADIO_ANALYTICS_ENABLED=False YOLO_CONFIG_DIR=/tmp/ultralytics PORT=7860
WORKDIR /app
RUN apt-get update && apt-get install -y --no-install-recommends libgl1 libglib2.0-0 \
    && rm -rf /var/lib/apt/lists/*
COPY requirements.txt requirements-dev.txt ./
RUN pip install -r requirements-dev.txt && pip check
COPY . .
RUN sha256sum -c models/SHA256SUMS && useradd --create-home --uid 10001 appuser \
    && chown -R appuser:appuser /app
USER appuser
EXPOSE 7860
HEALTHCHECK --interval=30s --timeout=5s --start-period=60s CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:' + __import__('os').environ.get('PORT','7860') + '/_stcore/health',timeout=4)"
CMD ["sh", "-c", "exec streamlit run app_streamlit.py --server.address=0.0.0.0 --server.port=$PORT"]
