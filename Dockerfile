# bookworm sabit: OpenJDK 17 bu Debian sürümünün deposunda var, trixie'de yok
FROM python:3.11-slim-bookworm

# procps: Spark'ın başlatma betikleri `ps` komutunu kullanır
RUN apt-get update \
    && apt-get install -y --no-install-recommends openjdk-17-jre-headless procps \
    && rm -rf /var/lib/apt/lists/*

# PySpark 3.5 ile birlikte denenmiş sürümler; tek tek yükseltmeyin
RUN pip install --no-cache-dir \
    pyspark==3.5.10 \
    numpy==1.26.4 \
    pandas==2.2.3 \
    pyarrow==18.1.0 \
    scikit-learn==1.6.1 \
    matplotlib==3.10.9 \
    jupyterlab==4.7.0

# Driver ve worker aynı Python'u kullansın
ENV PYSPARK_PYTHON=/usr/local/bin/python \
    PYSPARK_DRIVER_PYTHON=/usr/local/bin/python

# Root olmayan kullanıcı: bind-mount'a yazılan dosyalar Linux'ta root'a ait olmasın
ARG KULLANICI_UID=1000
RUN useradd --create-home --uid ${KULLANICI_UID} ogrenci
USER ogrenci
WORKDIR /workspace

EXPOSE 8888 4040

# Token yok; erişimi docker-compose.yml'deki 127.0.0.1 bağlaması sınırlar.
# allow_remote_access=False, Host başlığı localhost olmayan istekleri reddeder (DNS rebinding).
CMD ["jupyter", "lab", "--ip=0.0.0.0", "--port=8888", "--no-browser", \
     "--IdentityProvider.token=", "--ServerApp.allow_remote_access=False"]
