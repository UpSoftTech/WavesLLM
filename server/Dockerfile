FROM python:3.11-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

EXPOSE 8000

# NOTE: set WAVESLLM_API_KEY as an environment variable in your hosting
# platform's dashboard before deploying — see README.md. The container
# does not generate a key for you automatically, on purpose, so you
# always know exactly what your key is.
CMD ["uvicorn", "app:app", "--host", "0.0.0.0", "--port", "8000"]
