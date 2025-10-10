FROM jupyter/pyspark-notebook:python-3.11

USER root
RUN mkdir -p /lakehouse && chown -R ${NB_UID}:${NB_GID} /lakehouse
USER ${NB_UID}

ENV JUPYTER_TOKEN=""
COPY notebooks/ /home/jovyan/work/
