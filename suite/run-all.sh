#!/bin/bash
# The full first pass: every model, settings off, low, medium, all 18 prompts. Resumable (run it again after a stop).
# Env: SUITE_URL, SUITE_OUT, SUITE_SANDBOX=docker, SUITE_DOCKER, SUITE_PAUSE_FLAG (see README.md).
cd "$(dirname "$0")"
MODELS=${MODELS:-swift15-mtp,thinkcap38,qwen38,qwenpi,swift15-oc-lora}
exec python3 run.py --models "$MODELS" --settings "${SETTINGS:-off,low,medium}" "$@"
