FROM python:3.13.16-slim-bookworm
WORKDIR /app
COPY lab/requirements.txt /tmp/requirements.txt
RUN pip install --no-cache-dir -r /tmp/requirements.txt
COPY lab /app/lab
CMD ["python", "-m", "lab.service"]
