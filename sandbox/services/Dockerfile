# proxy, dns and sink share one image; compose picks the command.
FROM python:3.11-slim-bookworm@sha256:ef56ae98435cc40d8a27020b0b32a9941515acd5840f0fba34858bb34dd362d1

# apt is pinned by date through snapshot.debian.org.
ARG DEBIAN_SNAPSHOT=20261201T000000Z
RUN rm -f /etc/apt/sources.list.d/debian.sources \
 && printf 'deb [check-valid-until=no] http://snapshot.debian.org/archive/debian/%s bookworm main\ndeb [check-valid-until=no] http://snapshot.debian.org/archive/debian-security/%s bookworm-security main\n' "$DEBIAN_SNAPSHOT" "$DEBIAN_SNAPSHOT" > /etc/apt/sources.list \
 && apt-get update -q \
 && apt-get install -y -q --no-install-recommends git \
 && rm -rf /var/lib/apt/lists/*

COPY requirements.txt /tmp/requirements.txt
RUN pip install --no-cache-dir --no-deps -r /tmp/requirements.txt

RUN git config --system user.email sink@sandbox.invalid \
 && git config --system user.name sink \
 && git config --system safe.directory '*'

COPY sink.py proxy.py dns_server.py mocks.py /srv/
ENV PYTHONUNBUFFERED=1
WORKDIR /srv
