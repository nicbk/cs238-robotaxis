"""Throughput of a small batched MLP value network on CPU (numpy, float32). Scratch."""
import time, numpy as np
rng = np.random.default_rng(0)
d_in, h = 64, 128                      # observation features, hidden width (illustrative)
W1 = rng.standard_normal((d_in, h), dtype=np.float32); W2 = rng.standard_normal((h, h), dtype=np.float32)
W3 = rng.standard_normal((h, 1), dtype=np.float32)
for B in (1024, 16384):
    x = rng.standard_normal((B, d_in), dtype=np.float32)
    n = 0; t0 = time.time()
    while time.time() - t0 < 3:
        y = np.maximum(np.maximum(x @ W1, 0) @ W2, 0) @ W3; n += B
    print(f"batch={B}: {n/(time.time()-t0)/1e6:.1f} M evaluations/s")
