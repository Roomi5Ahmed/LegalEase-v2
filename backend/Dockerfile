FROM python:3.12-slim

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

RUN mkdir -p uploads

# Swap setup script — creates swap on the persistent volume for models
RUN printf '#!/bin/bash\n\
if [ -d /data ] && ! swapon --show | grep -q /data/swapfile; then\n\
  if [ ! -f /data/swapfile ]; then\n\
    dd if=/dev/zero of=/data/swapfile bs=1M count=512 status=none\n\
    chmod 600 /data/swapfile\n\
    mkswap /data/swapfile >/dev/null 2>&1\n\
  fi\n\
  swapon /data/swapfile 2>/dev/null || true\n\
fi\n\
exec uvicorn app.main:app --host 0.0.0.0 --port 8000\n' > /entrypoint.sh && chmod +x /entrypoint.sh

CMD ["/entrypoint.sh"]
