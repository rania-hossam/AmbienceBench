# Source this before any step:  source scripts/env.sh
# Large intermediate files (preprocessed and augmented images, model weights) go under AMBIENCEBENCH_WORK.
export AMBIENCEBENCH_WORK="${AMBIENCEBENCH_WORK:-$PWD/work}"
export CUDA_DEVICE_ORDER=PCI_BUS_ID
export CUDA_VISIBLE_DEVICES="${CUDA_VISIBLE_DEVICES:-0}"        # one card; models run one after another
export HF_HOME="$AMBIENCEBENCH_WORK/hf"
export TMPDIR="$AMBIENCEBENCH_WORK/tmp" XDG_CACHE_HOME="$AMBIENCEBENCH_WORK/cache"
export VLLM_NO_USAGE_STATS=1 DO_NOT_TRACK=1 HF_HUB_DISABLE_TELEMETRY=1
mkdir -p "$AMBIENCEBENCH_WORK" "$TMPDIR"
[ -f "$AMBIENCEBENCH_WORK/.venv/bin/activate" ] && source "$AMBIENCEBENCH_WORK/.venv/bin/activate"
true
