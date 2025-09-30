FROM python:3.11-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1
WORKDIR /app
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential gcc libxml2 libxslt1.1 libxslt1-dev libxml2-dev \
    && rm -rf /var/lib/apt/lists/*
COPY requirements.txt ./
RUN pip install -r requirements.txt
COPY app ./app
RUN mkdir -p /data/License/Contracts /data/License/Forms /data/License/Reports
EXPOSE 10000
ENV PORT=10000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "10000"]
