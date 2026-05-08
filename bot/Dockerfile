FROM python:3.12.9-slim

WORKDIR /app

# RUN echo "deb https://mirror.arvancloud.ir/debian bookworm main contrib non-free non-free-firmware" > /etc/apt/sources.list

RUN apt-get update -y \
    && apt-get install -y python3-dev build-essential libmariadb-dev pkg-config \
    && apt-get install -y libgl1 libglib2.0-0 \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt requirements.txt

RUN pip install --no-cache-dir -r requirements.txt mysqlclient

COPY . .

CMD ["python", "main.py"]
