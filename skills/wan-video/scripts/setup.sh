#!/usr/bin/env bash
# Install Wan2.2 (https://github.com/Wan-Video/Wan2.2) for the wan-video skill.
#
# Usage:
#   bash setup.sh                     # code + Python deps only
#   bash setup.sh ti2v-5B             # ...plus weights for one model
#   bash setup.sh t2v-A14B i2v-A14B   # ...plus weights for several
#   bash setup.sh all                 # every model (several hundred GB)
#
# Environment:
#   WAN_HOME         install root            (default: ~/.cache/wan-video)
#   WAN_REF          git commit/tag to pin   (default: pinned commit below)
#   WAN_TORCH_INDEX  PyTorch wheel index     (default: PyTorch default; use
#                    https://download.pytorch.org/whl/cpu for a no-GPU smoke test)
#   WAN_EXTRAS       space separated: s2v animate   (extra requirement sets)
#   HF_ENDPOINT      Hugging Face mirror, if needed
set -euo pipefail

WAN_HOME="${WAN_HOME:-$HOME/.cache/wan-video}"
WAN_REF="${WAN_REF:-1ea34ff48f87168174e12956e200b1d908b1c5ff}"
REPO_URL="https://github.com/Wan-Video/Wan2.2.git"
REPO_DIR="$WAN_HOME/Wan2.2"
VENV_DIR="$WAN_HOME/venv"
MODELS_DIR="$WAN_HOME/models"

log() { printf '[wan-setup] %s\n' "$*"; }

mkdir -p "$WAN_HOME" "$MODELS_DIR"

# 1. Code, pinned so a moving main branch cannot change behaviour under us.
if [ ! -d "$REPO_DIR/.git" ]; then
  log "cloning Wan2.2 into $REPO_DIR"
  git clone "$REPO_URL" "$REPO_DIR"
fi
git -C "$REPO_DIR" fetch --quiet origin || log "fetch failed, using the local checkout"
git -C "$REPO_DIR" checkout --quiet "$WAN_REF"
log "code at $(git -C "$REPO_DIR" rev-parse --short HEAD)"

# 2. Python environment. Wan2.2 needs numpy<2, which has no wheels for 3.13+.
if [ ! -x "$VENV_DIR/bin/python" ]; then
  if command -v uv >/dev/null 2>&1; then
    uv venv --quiet --seed --python 3.11 "$VENV_DIR"
  else
    PY=""
    for c in python3.11 python3.12 python3.10; do
      if command -v "$c" >/dev/null 2>&1; then PY="$c"; break; fi
    done
    [ -n "$PY" ] || { log "need Python 3.10, 3.11 or 3.12 (or uv)"; exit 1; }
    "$PY" -m venv "$VENV_DIR"
  fi
fi
PIP=("$VENV_DIR/bin/python" -m pip --disable-pip-version-check)
"${PIP[@]}" install --quiet --upgrade pip setuptools wheel

# 3. Dependencies. torch first, flash_attn last and optional: the code falls
#    back to PyTorch attention when it is missing.
if [ -n "${WAN_TORCH_INDEX:-}" ]; then
  "${PIP[@]}" install --quiet torch torchvision torchaudio --index-url "$WAN_TORCH_INDEX"
else
  "${PIP[@]}" install --quiet "torch>=2.4.0" "torchvision>=0.19.0" torchaudio
fi
grep -v '^flash_attn' "$REPO_DIR/requirements.txt" > "$WAN_HOME/requirements.core.txt"
"${PIP[@]}" install --quiet -r "$WAN_HOME/requirements.core.txt" "huggingface_hub[cli]"
if "$VENV_DIR/bin/python" -c 'import torch,sys; sys.exit(0 if torch.cuda.is_available() else 1)'; then
  "${PIP[@]}" install --quiet flash_attn --no-build-isolation \
    || log "flash_attn did not build; continuing without it (slower attention)"
else
  log "no CUDA device visible; skipping flash_attn"
fi
for extra in ${WAN_EXTRAS:-}; do
  log "installing extras: $extra"
  (cd "$REPO_DIR" && "${PIP[@]}" install --quiet -r "requirements_${extra}.txt")
done

# 4. Weights.
repo_for() {
  case "$1" in
    t2v-A14B) echo "Wan-AI/Wan2.2-T2V-A14B" ;;
    i2v-A14B) echo "Wan-AI/Wan2.2-I2V-A14B" ;;
    ti2v-5B) echo "Wan-AI/Wan2.2-TI2V-5B" ;;
    s2v-14B) echo "Wan-AI/Wan2.2-S2V-14B" ;;
    animate-14B) echo "Wan-AI/Wan2.2-Animate-14B" ;;
    *) return 1 ;;
  esac
}
TASKS=("$@")
if [ "${1:-}" = "all" ]; then TASKS=(t2v-A14B i2v-A14B ti2v-5B s2v-14B animate-14B); fi
for task in "${TASKS[@]}"; do
  repo="$(repo_for "$task")" || { log "unknown model: $task"; exit 1; }
  dest="$MODELS_DIR/${repo#Wan-AI/}"
  log "downloading $repo to $dest"
  "$VENV_DIR/bin/huggingface-cli" download "$repo" --local-dir "$dest"
done

# 5. Smoke test. Wan2.2 touches CUDA at import time, so the CLI itself only
#    loads on a GPU machine; without one we can still prove the deps import.
"$VENV_DIR/bin/python" -c 'import torch, torchvision, diffusers, transformers, accelerate, cv2, imageio, easydict, ftfy'
if "$VENV_DIR/bin/python" -c 'import torch,sys; sys.exit(0 if torch.cuda.is_available() else 1)'; then
  (cd "$REPO_DIR" && "$VENV_DIR/bin/python" generate.py --help >/dev/null)
  log "ok. WAN_HOME=$WAN_HOME"
else
  log "dependencies ok, but no CUDA device here: Wan2.2 will not run on this machine. WAN_HOME=$WAN_HOME"
fi
