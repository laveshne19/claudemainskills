#!/usr/bin/env bash
# Install ComfyUI and the Wan 2.2 TI2V-5B model on an Apple Silicon Mac.
#
# Usage:  bash setup-mac.sh [install-dir]      (default: ~/wan-mac)
#
# With 24 GB of memory or more it installs the full 5B model (about 18 GB).
# With 16 to 23 GB it installs the compressed GGUF version instead (about
# 9 GB), which is the only one that fits in that much memory.
# Safe to run again: finished steps are skipped and interrupted downloads
# resume. The 14B models (T2V, I2V, S2V, Animate) are not installed, because
# they need far more memory than a laptop has.
set -euo pipefail

DIR="${1:-$HOME/wan-mac}"
HF_REPO="Comfy-Org/Wan-2.2"

say() { printf '\n[wan-mac] %s\n' "$*"; }
die() { printf '\n[wan-mac] STOP: %s\n' "$*" >&2; exit 1; }

[ "$(uname -s)" = "Darwin" ] || die "this script is for macOS."
[ "$(uname -m)" = "arm64" ] || die "an Apple Silicon Mac (M1 or newer) is needed. Intel Macs cannot run this model."

MEM_GB=$(( $(sysctl -n hw.memsize) / 1073741824 ))
FREE_GB=$(df -g "$HOME" | awk 'NR==2 {print $4}')
say "Chip: $(sysctl -n machdep.cpu.brand_string), memory: ${MEM_GB} GB, free disk: ${FREE_GB} GB"

[ "$MEM_GB" -ge 16 ] || die "${MEM_GB} GB of memory is too little. The 5B model needs 16 GB at the very least, 32 GB to be comfortable."
[ "$FREE_GB" -ge 30 ] || die "only ${FREE_GB} GB free. About 30 GB is needed for the models and ComfyUI."
if [ "$MEM_GB" -ge 24 ]; then MODE=full; else MODE=lite; fi
say "Install mode: $MODE"
if [ "$MODE" = lite ]; then
  say "Note: ${MEM_GB} GB is the minimum. The compressed model will be used. Close other apps while rendering and keep clips short."
fi

PY=""
for c in python3.12 python3.11 python3.13 python3; do
  if command -v "$c" >/dev/null 2>&1 && "$c" -c 'import sys; sys.exit(0 if (3,10) <= sys.version_info[:2] <= (3,13) else 1)'; then
    PY="$c"; break
  fi
done
# Macs often have only a too-new python3 on the PATH; uv may hold a usable one.
if [ -z "$PY" ] && command -v uv >/dev/null 2>&1; then
  PY="$(uv python find --system '>=3.10,<3.14' 2>/dev/null || true)"
fi
[ -n "$PY" ] || die "Python 3.10 to 3.13 not found. Install it with: brew install python@3.12"
command -v git >/dev/null 2>&1 || die "git not found. Install the Xcode command line tools with: xcode-select --install"

mkdir -p "$DIR"
cd "$DIR"

if [ ! -d ComfyUI/.git ]; then
  say "Downloading ComfyUI"
  git clone --depth 1 https://github.com/comfyanonymous/ComfyUI.git
fi

if [ ! -x venv/bin/python ]; then
  say "Creating the Python environment"
  "$PY" -m venv venv
fi

say "Installing Python packages (a few minutes the first time)"
venv/bin/pip install --quiet --upgrade pip
venv/bin/pip install --quiet torch torchvision torchaudio
venv/bin/pip install --quiet -r ComfyUI/requirements.txt
venv/bin/pip install --quiet "huggingface_hub[cli]"

venv/bin/python - <<'PY'
import torch
ok = torch.backends.mps.is_available()
print(f"[wan-mac] torch {torch.__version__}, Apple GPU available: {ok}")
raise SystemExit(0 if ok else 1)
PY

fetch() {  # fetch <HF repo> <path inside the repo> <ComfyUI models subfolder>
  local repo="$1" src="$2" sub="$3" name
  name="$(basename "$src")"
  if [ -s "ComfyUI/models/$sub/$name" ]; then
    say "Already have $name"
    return
  fi
  say "Downloading $name"
  # Newer huggingface_hub ships "hf"; older ones only "huggingface-cli".
  local hf=venv/bin/hf
  [ -x "$hf" ] || hf=venv/bin/huggingface-cli
  "$hf" download "$repo" "$src" --local-dir "$DIR/hf-cache"
  mkdir -p "ComfyUI/models/$sub"
  mv "$DIR/hf-cache/$src" "ComfyUI/models/$sub/$name"
}

fetch "$HF_REPO" split_files/vae/wan2.2_vae.safetensors vae
if [ "$MODE" = full ]; then
  fetch "$HF_REPO" split_files/text_encoders/umt5_xxl_fp8_e4m3fn_scaled.safetensors text_encoders
  fetch "$HF_REPO" split_files/diffusion_models/wan2.2_ti2v_5B_fp16.safetensors diffusion_models
else
  if [ ! -d ComfyUI/custom_nodes/ComfyUI-GGUF/.git ]; then
    say "Adding the GGUF loader to ComfyUI"
    git clone --depth 1 https://github.com/city96/ComfyUI-GGUF.git ComfyUI/custom_nodes/ComfyUI-GGUF
  fi
  venv/bin/pip install --quiet -r ComfyUI/custom_nodes/ComfyUI-GGUF/requirements.txt
  fetch city96/umt5-xxl-encoder-gguf umt5-xxl-encoder-Q5_K_M.gguf text_encoders
  fetch QuantStack/Wan2.2-TI2V-5B-GGUF Wan2.2-TI2V-5B-Q5_K_M.gguf unet
fi
rm -rf "$DIR/hf-cache"

cat > start-comfy.sh <<EOF
#!/usr/bin/env bash
# Start ComfyUI for Wan 2.2. Then open http://127.0.0.1:8188 in a browser.
cd "$DIR/ComfyUI"
PYTORCH_ENABLE_MPS_FALLBACK=1 exec "$DIR/venv/bin/python" main.py --listen 127.0.0.1 --port 8188 "\$@"
EOF
chmod +x start-comfy.sh

say "Done. Start it with:  $DIR/start-comfy.sh"
say "In ComfyUI choose Workflow, Browse Templates, Video, 'Wan 2.2 5B video generation'."
if [ "$MODE" = lite ]; then
  say "Lite mode: in that workflow swap 'Load Diffusion Model' for 'Unet Loader (GGUF)' and 'Load CLIP' for 'CLIPLoader (GGUF)', type wan."
  say "For a first test use 480x832, 25 frames. Expect a long wait, possibly 15 minutes or more."
else
  say "For a first test use 480x832, 33 frames. Expect several minutes for a short clip."
fi
