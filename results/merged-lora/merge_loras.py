#!/usr/bin/env python3
"""Merge two Qwen4 LoRA GGUF adapters into one LoRA GGUF.

v5b: rank 16, alpha 16, targets attn_output/ffn_down_shexp/ssm_out (scale=1)
fix: rank 37, alpha 37, target output.weight (scale=1)

GGUF stores a single adapter.lora.alpha per file and llama.cpp computes
scale = alpha / rank.  We keep alpha=16 so v5b tensors stay untouched and
multiply fix's lora_b by 37/16 so its effective scale is still 1.
"""
import sys
import numpy as np
from gguf import GGUFReader, GGUFWriter

V5B = '/home/akhodyrev/models/loras/qwen4-ru-stylev5b-f16.gguf'
FIX = '/home/akhodyrev/models/loras/qwen4-multilingual-fix.gguf'
OUT = '/home/akhodyrev/models/loras/qwen4-ru-stylev5b-multilingual-fix-f16.gguf'

ALPHA = 16.0
FIX_FACTOR = 37.0 / 16.0

w = GGUFWriter(OUT, 'qwen4exp')
w.add_architecture()
w.add_type('adapter')
w.add_string('adapter.type', 'lora')
w.add_float32('adapter.lora.alpha', ALPHA)
w.add_name('Qwen4 Ru Style v5b + Multilingual Fix LoRA (merged)')
w.add_string('general.finetune', 'gguf')
w.add_quantization_version(2)
w.add_string('general.description',
             'Merged Qwen4 LoRA: v5b (rank 16, alpha 16) + Multilingual-Fix v3.2 '
             '(rank 37, alpha 37; lora_b scaled by 37/16 to keep scale 1 with '
             'a single alpha=16). Built 2027-01-02.')

n = 0
for t in GGUFReader(V5B).tensors:
    w.add_tensor(t.name, np.array(t.data, copy=True))
    n += 1
print(f'v5b tensors: {n}')

fix = GGUFReader(FIX)
for t in fix.tensors:
    arr = np.array(t.data, copy=True)
    if t.name.endswith('.lora_b'):
        before = float(np.max(np.abs(arr)))
        arr = (arr.astype(np.float32) * FIX_FACTOR).astype(np.float16)
        after = float(np.max(np.abs(arr)))
        print(f'fix {t.name}: shape={arr.shape} maxabs {before:.6g} -> {after:.6g}')
    if not np.all(np.isfinite(arr)):
        raise SystemExit(f'non-finite values in {t.name}')
    w.add_tensor(t.name, arr)
    n += 1

w.write_header_to_file()
w.write_kv_data_to_file()
w.write_tensors_to_file()
w.close()
print(f'wrote {OUT}: {n} tensors')

r = GGUFReader(OUT)
print('metadata:')
for k, f in r.fields.items():
    if k.startswith('adapter') or k in ('general.architecture', 'general.type', 'general.name'):
        try:
            v = f.contents()
        except Exception:
            v = f.parts
        print(' ', k, '=', v)
print('tensor count:', len(r.tensors))
print('targets:', sorted({t.name.split('.weight')[0].split('blk.')[-1] if 'blk.' in t.name else t.name for t in r.tensors})[:8], '...')
