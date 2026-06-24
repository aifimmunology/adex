# FROM google/cloud-sdk:527.0.0-stable
FROM debian:stable-slim

ARG REMOTE_WORKSPACE=/home/workspace

ARG APP_FILEPATH=${REMOTE_WORKSPACE}/app.py
ARG REQUIREMENTS_FILEPATH=${REMOTE_WORKSPACE}/pixi.toml

COPY . ${REMOTE_WORKSPACE}
RUN chmod +x ${REMOTE_WORKSPACE}/dash-build.sh
RUN chmod +x ${REMOTE_WORKSPACE}/dash-entrypoint.sh

ENV REQUIREMENTS_FILEPATH=${REQUIREMENTS_FILEPATH}
RUN /${REMOTE_WORKSPACE}/dash-build.sh

RUN curl -fsSL https://pixi.sh/install.sh | bash -s -- --yes

ENV PATH="/root/.pixi/bin:${PATH}"

ENV APP_FILEPATH=${APP_FILEPATH}

ENTRYPOINT ["/home/workspace/dash-entrypoint.sh"]

# locally build docker image on a M-series Mac computer. only use with debian container
# docker buildx build --tag sc-deg-explorer:simplify-gsea .

# run docker image
# docker run -p 8050:8050 sc-deg-explorer:simplify-gsea