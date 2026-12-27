FROM docker.io/library/python:3.13-slim-trixie@sha256:493c6c74ffc9a9c235ac232846b1fef2820e08dcdf3ac3218b31a9ca074ff66d
WORKDIR /app
COPY deploy/e3/requirements.txt /build/requirements.txt
RUN python -m pip install --no-cache-dir --disable-pip-version-check --require-hashes --only-binary=:all: -r /build/requirements.txt && python -m pip check
COPY snakelab/ ./snakelab/
COPY prototypes/ ./prototypes/
COPY examples/transformer-epsilon.json ./examples/
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 HOME=/tmp
USER 65532:65532
ENTRYPOINT ["python"]
CMD ["-B", "-m", "prototypes.e3.smoke"]
