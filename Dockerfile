FROM python:3.12-slim
WORKDIR /app
COPY pyproject.toml README.md ./
COPY pillowtest ./pillowtest
RUN pip install --no-cache-dir .
ENV PILLOWTEST_DB_PATH=/tmp/pillowtest.db PORT=8000
RUN useradd --create-home app
USER app
EXPOSE 8000
CMD ["sh", "-c", "uvicorn --factory pillowtest.api.app:create_app --host 0.0.0.0 --port ${PORT}"]
