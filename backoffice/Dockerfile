FROM python:3.13-slim

WORKDIR /app

COPY requirements.txt .

RUN pip install --no-cache-dir -r requirements.txt

COPY *.py ./backoffice/
COPY templates/ ./backoffice/templates/
COPY static/ ./backoffice/static/

EXPOSE 5002

CMD ["python", "-m", "flask", "--app", "backoffice.app", "run", "--host", "0.0.0.0", "--port", "5002"]
