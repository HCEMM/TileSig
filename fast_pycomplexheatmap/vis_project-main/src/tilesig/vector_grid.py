"""Apply the native vector colour mapping one row at a time."""

import numpy as np


def colour_index_rows(values, lo, hi):
    # Match scalar quantization, including the promotion rules of NumPy 1.x.
    dtype = np.asarray((values.dtype.type(0) - lo) / (hi - lo) * 254 + 1).dtype
    for row in values:
        numeric = row.astype(dtype, copy=False)
        indices = np.clip((numeric - lo) / (hi - lo) * 254 + 1, 1, 255)
        indices[~np.isfinite(row)] = 0
        yield indices.astype(np.uint8).tobytes()
