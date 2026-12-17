FROM python:3.12-slim
RUN pip install --no-cache-dir anthropic
WORKDIR /app
COPY app.py .
CMD ["python", "-u", "app.py"]
