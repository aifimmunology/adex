FROM debian:stable-slim
RUN mkdir -p /opt/dash
WORKDIR /opt/dash
COPY dash-build.sh .
COPY dash-entrypoint.sh .
COPY . .
RUN chmod +x dash-build.sh
RUN chmod +x dash-entrypoint.sh
RUN ./dash-build.sh
ENTRYPOINT ["/opt/dash/dash-entrypoint.sh"]
