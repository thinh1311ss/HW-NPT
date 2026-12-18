FROM python:3.11-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY main.py .
COPY src/ src/
COPY tests/ tests/
RUN python -m unittest discover -s tests -v && mkdir data && chown 10001:10001 data
USER 10001:10001
CMD ["python", "main.py"]
