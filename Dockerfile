FROM python:3.13-slim
WORKDIR /opt/bridge
COPY pegasus_bridge/ ./pegasus_bridge/
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUTF8=1 PYTHONUNBUFFERED=1 \
    BRIDGE_SOURCE=/source BRIDGE_LIBRARY=/library BRIDGE_REPORTS=/data
USER 1000:1000
ENTRYPOINT ["python", "-m", "pegasus_bridge"]
CMD ["--help"]
