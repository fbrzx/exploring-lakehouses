#!/usr/bin/env bash
set -euo pipefail

: "${SPARK_HOME:=/opt/spark}"

case "${SPARK_MODE:-}" in
  master)
    exec "${SPARK_HOME}/bin/spark-class" org.apache.spark.deploy.master.Master \
      --host "${SPARK_MASTER_HOST:-spark-master}" \
      --port "${SPARK_MASTER_PORT:-7077}" \
      --webui-port "${SPARK_MASTER_WEBUI_PORT:-8080}"
    ;;
  worker)
    MASTER_URL="${SPARK_MASTER_URL:-spark://spark-master:7077}"
    exec "${SPARK_HOME}/bin/spark-class" org.apache.spark.deploy.worker.Worker \
      "${MASTER_URL}" \
      --webui-port "${SPARK_WORKER_WEBUI_PORT:-8081}" \
      --cores "${SPARK_WORKER_CORES:-2}" \
      --memory "${SPARK_WORKER_MEMORY:-2G}"
    ;;
  *)
    exec "$@"
    ;;
esac
