FROM python:3.12.9-slim

WORKDIR /app

RUN apt-get update -y \
    && apt-get install -y --no-install-recommends \
        python3-dev \
        build-essential \
        libmariadb-dev \
        pkg-config \
        libgl1 \
        libglib2.0-0 \
        wget \
        gnupg \
        unzip \
        curl \
        jq \
        ffmpeg \
        ca-certificates \
        fonts-liberation \
        libappindicator3-1 \
        libasound2 \
        libatk-bridge2.0-0 \
        libatk1.0-0 \
        libcairo2 \
        libcups2 \
        libdbus-1-3 \
        libdrm2 \
        libgbm1 \
        libnspr4 \
        libnss3 \
        libxcomposite1 \
        libxdamage1 \
        libxrandr2 \
        xdg-utils \
    && rm -rf /var/lib/apt/lists/*

# Install Deno for yt-dlp EJS / YouTube n-challenge solving
RUN curl -fsSL https://deno.land/install.sh | sh

ENV DENO_INSTALL=/root/.deno
ENV PATH="${DENO_INSTALL}/bin:${PATH}"

COPY requirements.txt requirements.txt

RUN pip install --no-cache-dir -r requirements.txt gunicorn mysqlclient

COPY . .

CMD ["gunicorn", "Consult.wsgi:application", "--bind", "0.0.0.0:8000"]