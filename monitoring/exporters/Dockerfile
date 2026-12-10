FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY nutanix_exporter.py .
EXPOSE 9101
CMD ["python", "nutanix_exporter.py"]
