FROM bitnami/spark:3.5 AS base

USER root
COPY spark-config/ /opt/bitnami/spark/conf/
USER 1001

FROM base AS master
ENV SPARK_MODE=master
CMD ["/opt/bitnami/scripts/spark/entrypoint.sh", "/opt/bitnami/scripts/spark/run.sh"]

FROM base AS worker
ENV SPARK_MODE=worker
CMD ["/opt/bitnami/scripts/spark/entrypoint.sh", "/opt/bitnami/scripts/spark/run.sh"]
