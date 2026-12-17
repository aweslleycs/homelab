FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY app.py .
ENV PYTHONUNBUFFERED=1 APP_URLS=http://+:5002
USER 1000
EXPOSE 5002
CMD ["python", "app.py"]
