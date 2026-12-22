# Demo image — runs verification over fictional sample data only.
# No API keys, no live scraping, no network calls at runtime.
FROM python:3.12-slim
WORKDIR /app
COPY src ./src
COPY data ./data
COPY eval ./eval
COPY tests ./tests
COPY config.example.json README.md RESULTS.md ./
RUN useradd --create-home demo && chown -R demo /app
USER demo
CMD ["python3", "src/verify.py", "data/sample_jobs.json"]
