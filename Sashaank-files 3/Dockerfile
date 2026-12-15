FROM python:3.12-slim
WORKDIR /srv
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
ENV PYTHONPATH=/srv
CMD ["sh", "-c", "python data/generate.py && python -m scripts.setup && uvicorn app.api:app --host 0.0.0.0 --port 8000"]
