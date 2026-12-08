#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "${BASH_SOURCE[0]}")"
run_dir=pancan_crossnn_published_balanced
train_python="${CROSSNN_PYTHON:-python3}"
train_script=02_train_crossnn_pancan_published.py
export OPENBLAS_NUM_THREADS=4 OMP_NUM_THREADS=4
exec >> "$run_dir/training.log" 2>&1
trap 'result=$?; printf "%s\n" "$result" > "$run_dir/exit_status"; printf "CrossNN run exit status: %s\n" "$result"' EXIT

printf 'CrossNN run started at %s\n' "$(date --iso-8601=seconds)"
"$train_python" -I - "$train_script" <<'PY'
import runpy
import sys

import torch

entry = runpy.run_path(sys.argv[1])
device = torch.device("cuda:0")
model = entry["DNN"](12, 3).to(device)
x = torch.arange(36, device=device).reshape(3, 12).to(torch.int8)
rows = torch.tensor([0, 2], device=device)
columns = torch.tensor([1, 3, 9], device=device)
explicit = torch.zeros((len(rows), 12), device=device)
explicit[:, columns] = x[rows[:, None], columns[None, :]].float()
gathered = entry["masked_logits"](model, x, rows, columns)
dense = model(explicit)
torch.testing.assert_close(gathered, dense, atol=1e-6, rtol=1e-6)
gathered_grad, = torch.autograd.grad(gathered.sum(), model.layer_out.weight)
dense_grad, = torch.autograd.grad(dense.sum(), model.layer_out.weight)
torch.testing.assert_close(gathered_grad, dense_grad, atol=0, rtol=0)
print("CUDA preflight: shared-mask logits and gradients verified.")
PY
"$train_python" -I -u "$train_script" train
"$train_python" -I -u "$train_script" evaluate
