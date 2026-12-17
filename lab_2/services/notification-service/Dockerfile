FROM python:3.12-slim
WORKDIR /app
RUN --mount=type=bind,target=/src cd /src && \
    (if [ -d wheels ]; then export PIP_NO_INDEX=1 PIP_FIND_LINKS=/src/wheels; fi; pip install --no-cache-dir -r requirements.txt) && cp -r common services gateway /app/
CMD ["python", "-m", "services.notification-service.main"]
