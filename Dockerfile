FROM python:3.12-slim
WORKDIR /app
RUN pip install --no-cache-dir pika redis
COPY worker.py dispatcher.py ./
ENV PYTHONUNBUFFERED=1
CMD ["python", "worker.py"]
