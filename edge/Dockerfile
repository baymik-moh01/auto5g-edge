FROM python:3.14-slim
WORKDIR /app
# dependencies first, so Docker caches this layer
COPY edge/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY edge/__init__.py edge/
COPY edge/app edge/app
COPY dashboard dashboard
# don't run as root
USER nobody
EXPOSE 8000
# one worker only: state is in memory
CMD ["uvicorn", "edge.app.main:app", "--host", "0.0.0.0", "--port", "8000"]
