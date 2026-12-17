FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app
COPY requirements.txt ./
RUN pip install --no-cache-dir --no-compile -r requirements.txt \
    && mkdir /data && chown 10001:10001 /data
COPY common/ common/
COPY services/notification-service/ app/
USER 10001:10001
CMD ["python", "-m", "app.main"]
