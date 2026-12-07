# Python 3.10 + JDK 17 + bibliotecas de requirements.txt (ver docs/DECISOES.md)
FROM python:3.10-slim-bookworm
ENV DEBIAN_FRONTEND=noninteractive PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
RUN apt-get update \
 && apt-get install -y --no-install-recommends openjdk-17-jre-headless procps tini \
 && rm -rf /var/lib/apt/lists/*
ENV JAVA_HOME=/usr/lib/jvm/java-17-openjdk-amd64
WORKDIR /app
COPY requirements.txt /app/requirements.txt
RUN pip install --no-cache-dir -r requirements.txt
COPY . /app
RUN chmod +x /app/run.sh
ENV PATH="/app:${PATH}"
ENTRYPOINT ["/usr/bin/tini", "--"]
CMD ["bash"]
