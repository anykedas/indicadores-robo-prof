FROM python:3.12-slim
WORKDIR /app
RUN pip install --no-cache-dir fastapi uvicorn google-genai cryptography psycopg[binary] python-multipart pypdf fastembed httpx
RUN pip install --no-cache-dir lark==1.2.2 openpyxl==3.1.5
COPY *.py ./
CMD ["uvicorn","main:app","--host","0.0.0.0","--port","8000"]
