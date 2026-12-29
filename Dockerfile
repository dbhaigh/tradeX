# MNQ Strategy Docker Image
# This Dockerfile builds a container for MNQ strategy execution

FROM python:3.12-slim

# Install dependencies
RUN apt-get update && apt-get install -y \\\
    python3-pip \\\
    && rm -rf /var/lib/apt/lists/*

# Create app directory
WORKDIR /app

# Copy requirements
COPY requirements*.txt .

# Install dependencies
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY . .

# Create data directory for persistence
RUN mkdir -p /app/data && chown -R $(id -u):$(id -g) /app/data

# Expose port
EXPOSE 8080

# Run the application
CMD ["python", "main.py"]
