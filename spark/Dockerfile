FROM eclipse-temurin:17-jre-jammy AS base

ARG SPARK_VERSION=3.5.1
ARG HADOOP_VERSION=3

ENV SPARK_HOME=/opt/spark \
    PATH=/opt/spark/bin:/opt/spark/sbin:$PATH \
    SPARK_NO_DAEMONIZE=1

RUN apt-get update && \
    apt-get install -y --no-install-recommends curl ca-certificates tini python3 procps && \
    rm -rf /var/lib/apt/lists/*

RUN mkdir -p "${SPARK_HOME}" && \
    curl -fsSL "https://archive.apache.org/dist/spark/spark-${SPARK_VERSION}/spark-${SPARK_VERSION}-bin-hadoop${HADOOP_VERSION}.tgz" \
    | tar -xz --strip-components=1 -C "${SPARK_HOME}" && \
    ln -s "${SPARK_HOME}/conf" /etc/spark && \
    mkdir -p /lakehouse

COPY spark-config/ "${SPARK_HOME}/conf/"
COPY entrypoint.sh /entrypoint.sh

RUN chmod +x /entrypoint.sh

WORKDIR /opt/spark

ENTRYPOINT ["/usr/bin/tini", "--", "/entrypoint.sh"]
CMD ["bash"]
