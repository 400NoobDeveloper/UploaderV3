# stage: base
FROM python:3.11-slim

# Install dependencies
RUN pip install --no-cache-dir \
    requests \
    telethon \
    motor \
    pymongo \
    aiohttp \
    pillow \
    ffmpeg \
    psutil \
    python-dotenv \
    pyyaml \
    tqdm \
    aiofiles

# Create app directory
WORKDIR /app

# Copy requirements and install
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy source code
COPY . .

# Create non-root user
RUN useradd -m appuser && chown -R appuser:appuser /app
USER appuser

# Expose port
EXPOSE 8000

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
    CMD curl -f http://localhost:8000/health || exit 1

# Start command
CMD ["python3", "bot.py"]
