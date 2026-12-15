FROM python:3.14-slim
WORKDIR /app
ENV PYTHONPATH=/app/backend PYTHONUNBUFFERED=1 OPENBLAS_NUM_THREADS=2
COPY backend/requirements.txt /app/requirements.txt
RUN pip install --no-cache-dir -r requirements.txt
COPY backend /app/backend
COPY training /app/training
CMD ["sh", "/app/backend/start.sh"]
