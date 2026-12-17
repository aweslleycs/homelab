FROM python:3.12-slim
RUN pip install --no-cache-dir "aiohttp==3.*" "prometheus-client==0.*"
WORKDIR /app
COPY borda.py carga.py semente.py /app/
ENV PYTHONUNBUFFERED=1
USER 1000
CMD ["python", "borda.py"]
