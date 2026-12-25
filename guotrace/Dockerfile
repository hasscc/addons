FROM docker.m.daocloud.io/library/python:3.11-slim-trixie

ARG GITHUB_DOMAIN=ghrp.hacs.vip
ARG GUOTRACE_REF=d8c71f81b0969dc7b377e7656174e76c5996a595
ARG GUOTRACE_VERSION=0.4.1
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    LANG=C.UTF-8 \
    TZ=Asia/Shanghai \
    HOME=/tmp/home

RUN sed -i -e "s|http://deb.debian.org|https://mirrors.ustc.edu.cn|g" /etc/apt/sources.list.d/debian.sources && \
    apt-get -o Acquire::Retries=2 update && \
    apt-get -o Acquire::Retries=2 install -y --no-install-recommends \
      chromium fonts-noto-cjk ca-certificates tzdata curl && \
    rm -rf /var/lib/apt/lists/* && \
    (test -x /usr/bin/python3 || ln -s /usr/local/bin/python /usr/bin/python3)

WORKDIR /app

RUN echo "GuoTrace upstream ${GUOTRACE_VERSION}" && \
    curl -fsSL --retry 3 "https://${GITHUB_DOMAIN}/bilezhou/guotrace-docker/archive/${GUOTRACE_REF}.tar.gz" -o /tmp/guotrace.tar.gz && \
    mkdir -p /tmp/guotrace-src && \
    tar -xzf /tmp/guotrace.tar.gz -C /tmp/guotrace-src && \
    cp -a /tmp/guotrace-src/*/docker/. /app/ && \
    rm -rf /tmp/guotrace-src /tmp/guotrace.tar.gz

RUN python3 -c 'import json,sys;v=json.load(open("/app/bridge/custom_components/guotrace_bridge/manifest.json"))["version"];print("GuoTrace manifest",v);sys.exit(0 if v==sys.argv[1] else "version mismatch: "+v+" != "+sys.argv[1])' "${GUOTRACE_VERSION}"

COPY hass_patch.py /tmp/hass_patch.py
RUN python3 /tmp/hass_patch.py && rm -f /tmp/hass_patch.py

RUN pip install --no-cache-dir --index-url https://mirrors.aliyun.com/pypi/simple -r requirements.txt && pip check

RUN groupadd -g 12001 parcel && useradd -u 12001 -g parcel -M parcel && \
    install -d -m 700 -o parcel -g parcel /data

COPY ingress_proxy.py launcher.py /app/
COPY run.sh /run.sh
RUN chmod 755 /run.sh

EXPOSE 8443
ENTRYPOINT ["/run.sh"]
