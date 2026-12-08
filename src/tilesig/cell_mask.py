"""Cell display states kept separate from the prepared numeric matrix."""
from dataclasses import dataclass, replace

import numpy as np
import pandas as pd
from matplotlib.colors import to_hex

from .gpu_raster import OrderedMatrix


# Stored states are 0 for observed, 1 for missing, and 2 for masked.
MASKED = 2


@dataclass(frozen=True)
class CellMask:
    states: pd.DataFrame
    masked_color: str
    only_missing: bool = False
    missing_label: str = 'Missing'

    @classmethod
    def from_input(cls, frame, mask, mask_col):
        rows, columns = frame.index.map(str), frame.columns.map(str)
        if isinstance(mask, pd.DataFrame):
            if not all(pd.api.types.is_bool_dtype(dtype) for dtype in mask.dtypes):
                raise TypeError('mask must contain boolean values')
            labels = mask.index.map(str), mask.columns.map(str)
            if any(not axis.is_unique or set(axis) != set(ids)
                   for axis, ids in zip(labels, (rows, columns))):
                raise ValueError('mask row and column identifiers must match the input matrix')
            labelled = mask.set_axis(labels[0], axis=0).set_axis(labels[1], axis=1)
            labelled = labelled.reindex(index=rows, columns=columns)
            if labelled.isna().to_numpy().any():
                raise ValueError('mask must contain nonmissing boolean values')
            mask = labelled.to_numpy(dtype=bool)
        else:
            mask = np.asarray(mask)
            if mask.shape != frame.shape:
                raise ValueError('mask shape must match the input matrix')
            if mask.dtype.kind != 'b':
                raise TypeError('mask must contain boolean values')

        states = frame.isna().to_numpy().astype(np.uint8)
        states[mask] = MASKED
        return cls(pd.DataFrame(states, index=rows, columns=columns), to_hex(mask_col))

    @classmethod
    def from_missing(cls, missing, *, label='No finite values'):
        states = missing.astype(np.uint8)
        states.index = states.index.map(str)
        states.columns = states.columns.map(str)
        return cls(states, '#F3D8A1', only_missing=True, missing_label=label)

    def displayed(self, plot):
        """Return a bounded-indexing view in the current physical cell order."""
        rows = self.states.index.get_indexer(plot.row_names)
        columns = self.states.columns.get_indexer(plot.col_names)
        if (rows < 0).any() or (columns < 0).any():
            raise ValueError('mask identifiers must match the displayed matrix')
        return OrderedMatrix(self.states.to_numpy(copy=False), rows, columns)

    def colors(self, plot):
        return to_hex(plot._visual_options.get('na_col', '#BEBEBE')), self.masked_color

    def subset(self, rows, columns):
        return replace(self, states=self.states.loc[rows.map(str), columns.map(str)].copy())

    def rename(self, row_map, column_map):
        return replace(self, states=self.states.rename(index=row_map, columns=column_map))
