FROM mcr.microsoft.com/playwright/python:v1.49.1-noble

WORKDIR /app

ENV PYTHONUNBUFFERED=1
ENV PLAYWRIGHT_BROWSERS_PATH=/ms-playwright
ENV GROUND_TRUTH=/app/data/ground_truth.jsonl
ENV UPLOAD_DIR=/tmp/uploads

COPY backend/requirements.txt /app/requirements.txt
RUN pip install --no-cache-dir -r /app/requirements.txt \
 && python -m playwright install chromium

COPY backend/app /app/app
COPY data/ground_truth.jsonl /app/data/ground_truth.jsonl

# Fail the image build if Chromium cannot start inside this environment.
RUN python -c "from playwright.sync_api import sync_playwright; \
from app.browser import launch_chromium; \
p = sync_playwright().start(); \
b = launch_chromium(p); \
page = b.new_page(); \
page.goto('about:blank'); \
page.close(); \
b.close(); \
p.stop(); \
print('chromium ok')"

EXPOSE 8000

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
