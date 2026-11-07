# Meridian live demo backend — CPU-only, no external inference API.
#
# Build downloads the two GGUFs from Hugging Face and verifies each
# file's SHA-256 against the hashes published in router/providers.json
# before the image is accepted. The models are NOT copied from the
# build context (they are git-ignored and ~880 MB); they are fetched
# at build time so first start only has to load weights into memory.
#
# Build:  docker build -t meridian-demo -f demo/Dockerfile .
# Run:    docker run --rm -p 8181:8181 meridian-demo
# Health: curl localhost:8181/v1/demo/health

FROM python:3.12-slim

ENV PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

# llama-cpp-python builds its C++ extension from source: needs a
# compiler + CMake. libgomp1 is the OpenMP runtime it links at run
# time. curl fetches the model files below.
RUN apt-get update && apt-get install -y --no-install-recommends \
        build-essential cmake curl ca-certificates libgomp1 \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY requirements.txt ./
RUN pip install -r requirements.txt

COPY provider/ ./provider/
COPY router/ ./router/
COPY demo/ ./demo/

# Weights, fetched at build time and hash-checked against the registry.
# Sources (also in the repo README):
#   Qwen2.5-0.5B-Instruct Q4_K_M  <- Qwen/Qwen2.5-0.5B-Instruct-GGUF
#   SmolLM2-360M-Instruct Q8_0    <- HuggingFaceTB/SmolLM2-360M-Instruct-GGUF
ARG QWEN_SHA256=74a4da8c9fdbcd15bd1f6d01d621410d31c6fc00986f5eb687824e7b93d7a9db
ARG SMOL_SHA256=48ab3034d0dd401fbc721eb1df3217902fee7dab9078992d66431f09b7750201
RUN mkdir -p models \
    && curl -L --fail -o models/qwen2.5-0.5b-instruct-q4_k_m.gguf \
        https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct-GGUF/resolve/main/qwen2.5-0.5b-instruct-q4_k_m.gguf \
    && curl -L --fail -o models/smollm2-360m-instruct-q8_0.gguf \
        "https://huggingface.co/HuggingFaceTB/SmolLM2-360M-Instruct-GGUF/resolve/main/smollm2-360m-instruct-q8_0.gguf?download=true" \
    && echo "$QWEN_SHA256  models/qwen2.5-0.5b-instruct-q4_k_m.gguf" | sha256sum -c - \
    && echo "$SMOL_SHA256  models/smollm2-360m-instruct-q8_0.gguf" | sha256sum -c -

# Hugging Face Spaces sets $PORT (7860); plain docker runs use 8181.
EXPOSE 8181
CMD python demo/server.py --host 0.0.0.0 --port ${PORT:-8181}
