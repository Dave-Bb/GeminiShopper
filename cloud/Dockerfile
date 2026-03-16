FROM python:3.11-slim

WORKDIR /app

# Copy requirements first for better caching
COPY cloud/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy the agents module from project root
COPY agents ./agents

# Copy the cloud service code
COPY cloud/main.py ./cloud/

# Set environment variables
ENV PYTHONUNBUFFERED=1
ENV PORT=8080
ENV PYTHONPATH=/app

# Expose port
EXPOSE 8080

# Run the service from cloud directory
CMD exec uvicorn cloud.main:app --host 0.0.0.0 --port ${PORT} --workers 1
