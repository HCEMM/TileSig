"""
h5ad.py — Direct AnnData / h5ad integration for ClusterMapPlotter.

Read h5ad (or any AnnData-backed) files and plot them with the tilesig
package without manual CSV conversion.

Basic usage::

    from tilesig.h5ad import H5Data
    from tilesig.renderer import ClusterMapPlotter
    from tilesig.annotation import ExpressionAnnotation

    ds = H5Data("data/all.h5ad")

    # Subset to a few thousand cells + highly-variable genes (recommended)
    ds.subset(n_cells=2000, hv_genes=1000)

    cm = ClusterMapPlotter(
        df=ds.expr_df,                         # genes × cells
        annotations=[
            ds.obs_annotation("cell_type"),      # top annotation from obs
            ds.obs_annotation("batch"),
            ExpressionAnnotation(agg="mean", side="right"),
        ],
        row_dendro=True,
        col_dendro=False,
        col_cluster_map=ds.obs("leiden"),
        col_split=int(ds.obs("leiden").nunique()),
    )
    cm.save("output/plot.svg")

To use colour maps from anndata (e.g. ``adata.uns["cell_type_colors"]``) pass
the ``colors`` argument when creating the annotation — see :meth:`H5Data.obs_annotation`.
"""

from __future__ import annotations

import gc
import random
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from .annotation import SimpleAnnotation

# ---------------------------------------------------------------------------
# optional dependencies
# ---------------------------------------------------------------------------
try:
    import anndata as ad
    from scipy import sparse as _sp
except ImportError:
    ad = None  # type: ignore[assignment]
    _sp = None


# ---------------------------------------------------------------------------
# public helpers
# ---------------------------------------------------------------------------

def _is_sparse(x):
    """Return True if *x* is any known sparse matrix type."""
    if _sp is None:
        return False
    return _sp.issparse(x)


def _densify(x, order="C", dtype=np.float32):
    """Convert *x* to a dense numpy array (no-op if already dense)."""
    # AnnData backed CSR/CSC datasets are not scipy sparse matrices and do
    # not expose NumPy's array protocol. Materialize only when this explicit
    # dense-export helper is called; normal backed loading stays lazy.
    if hasattr(x, 'to_memory'):
        x = x.to_memory()
    if _is_sparse(x):
        return x.toarray(order=order).astype(dtype, copy=False)
    return np.ascontiguousarray(x, dtype=dtype)


def _available() -> bool:
    """Return True if the anndata package is installed."""
    return ad is not None


def _require_anndata():
    if not _available():
        raise ImportError(
            "anndata is required. Install it with:  pip install anndata"
        )


# ---------------------------------------------------------------------------
# H5Data — main class
# ---------------------------------------------------------------------------

class H5Data:
    """
    Wraps an AnnData object (loaded from an h5ad file) and provides
    convenience methods for the ClusterMapPlotter pipeline.

    Parameters
    ----------
    path_or_adata : str, Path, or anndata.AnnData
        Path to an ``.h5ad`` file, or an already-loaded ``AnnData`` object.
    backed : str or None
        If ``"r"``, open the h5ad in backed (read-only, on-demand HDF5) mode.
        Ignored when *path_or_adata* is already an ``AnnData``.
        See :func:`anndata.read_h5ad` for details.
    """

    # ── lifecycle -----------------------------------------------------------

    def __init__(
        self,
        path_or_adata: str | Path | Any = None,
        backed: str | None = None,
    ) -> None:
        _require_anndata()
        self._owns_file = False

        if path_or_adata is None:
            # Allow empty constructor for manual adata assignment
            self._adata = None  # type: ignore[assignment]
            return

        if isinstance(path_or_adata, ad.AnnData):
            self._adata = path_or_adata
            self._source = "AnnData object"
            return

        path = Path(path_or_adata)
        if not path.exists():
            raise FileNotFoundError(f"h5ad file not found: {path}")
        self._adata = ad.read_h5ad(str(path), backed=backed)
        self._owns_file = self._adata.isbacked
        self._source = str(path.resolve())
        print(f" [H5Data] Loaded: {self._source}")
        print(f"          Shape: {self.shape}  (cells={self.n_cells}, genes={self.n_genes})")
        if _is_sparse(self._adata.X):
            print(f"          X type: {type(self._adata.X).__name__}")

    def close(self) -> None:
        """Release this wrapper; close only a backing file opened by it.

        A caller-provided AnnData/file is borrowed and remains usable by its owner.
        Dependent MatrixSource views are invalid after this wrapper is closed.
        """
        if self._adata is not None and self._owns_file:
            self._adata.file.close()
        self._adata = None
        self._owns_file = False

    # ── properties ----------------------------------------------------------

    @property
    def adata(self):
        """Underlying AnnData object."""
        return self._adata

    @property
    def shape(self):
        """``(n_cells, n_genes)`` — anndata convention (cells × genes)."""
        return (self.n_cells, self.n_genes)

    @property
    def n_cells(self) -> int:
        """Number of observations (cells)."""
        return self._adata.n_obs

    @property
    def n_genes(self) -> int:
        """Number of variables (genes / features)."""
        return self._adata.n_vars

    @property
    def obs_names(self):
        """Cell / observation names."""
        return self._adata.obs_names

    @property
    def gene_names(self):
        """Gene / variable names."""
        return self._adata.var_names

    # ── subsetting / sampling -----------------------------------------------

    def subset(
        self,
        *,
        n_cells: int | None = None,
        n_genes: int | None = None,
        genes: list[str] | None = None,
        hv_genes: int | None = None,
        cell_subset: list[str] | pd.Index | None = None,
        gene_subset: list[str] | pd.Index | None = None,
        random_seed: int = 42,
        inplace: bool = True,
        max_subset_bytes: int | None = None,
        block_bytes: int = 8 * 1024**2,
    ) -> H5Data | None:
        """
        Subset or sample cells and/or genes, **in-place** by default.

        Parameters
        ----------
        n_cells : int, optional
            Randomly sample *n_cells* cells (without replacement).
        n_genes : int, optional
            Take the first *n_genes* genes (sorted by mean expression descending).
            Ignored when *hv_genes* is given.
        genes : list of str, optional
            Explicit list of gene names to select (intersection with available
            genes). When given, *n_genes* and *hv_genes* are ignored.
        hv_genes : int, optional
            Select top *hv_genes* highly-variable genes using ``var.mean_counts``
            or ``var.log1p_mean_counts``.  Falls back to ``var.n_cells``.
        cell_subset : list of str or pd.Index, optional
            Exact cell names to keep.
        gene_subset : list of str or pd.Index, optional
            Exact gene names to keep.
        random_seed : int
            Seed for random cell sampling.
        inplace : bool
            If True (default), modify this object in-place.  If False, return
            a new :class:`H5Data` with an independent subsetted AnnData.
        max_subset_bytes : int or None
            Copied-array/metadata payload budget in bytes. None uses256MiB for
            backed input; in-memory input keeps its existing unguarded copy
            behavior unless a budget is explicitly supplied. This is not a
            process-RSS limit. Backed ranking workspace is also preflighted.
        block_bytes : int
            Maximum individual numeric HDF5 read, default8MiB (minimum64bytes).
            AnnData's preloaded metadata and HDF5 caches are outside this limit.

        Notes
        -----
        Backed selections become independent in-memory AnnData objects; sparse
        CSR/CSC and stored dtype are preserved. Both axes are selected before
        copying. All aligned metadata/layers/raw are retained; raw keeps its full
        original feature axis and contributes to the budget. Oversized copies
        raise MemoryError; use matrix_source().subset(...) for a lazy view.
        In-place success closes an original file opened by this wrapper and
        invalidates its old MatrixSource views. Borrowed AnnData files are never
        closed here. Failed selection/copy leaves this object/file unchanged.
        An in-place call with no effective selection remains a no-op.

        Returns
        -------
        H5Data or None
            New object when *inplace=False*, otherwise None.
        """
        if self._adata is None:raise ValueError('H5Data is closed')
        if self._adata.isbacked and not self._adata.file.is_open:raise ValueError('H5Data backing file is closed')
        from .h5ad_subset import DEFAULT_MAX_BYTES, limits, copy_subset, _positions
        maximum=DEFAULT_MAX_BYTES if max_subset_bytes is None else max_subset_bytes
        maximum,block_bytes=limits(maximum,block_bytes)

        # ── gene selection ────────────────────────────────────────────────
        keep_genes = None

        if genes is not None:
            # Explicit gene list
            avail = set(self._adata.var_names)
            keep_genes = [g for g in genes if g in avail]
            missed = len(genes) - len(keep_genes)
            if missed:
                print(f" [H5Data] {missed}/{len(genes)} requested genes not in dataset")
            if not keep_genes:
                raise ValueError("No requested genes found in dataset")
        elif hv_genes is not None:
            keep_genes = self._top_hv_genes(hv_genes, max_bytes=maximum, block_bytes=block_bytes)
        elif n_genes is not None:
            keep_genes = self._top_expressed_genes(n_genes, max_bytes=maximum, block_bytes=block_bytes)
        elif gene_subset is not None:
            keep_genes = list(gene_subset)

        # ── cell selection ────────────────────────────────────────────────
        keep_cells = None

        if cell_subset is not None:
            keep_cells = list(cell_subset)
        elif n_cells is not None and n_cells < self.n_cells:
            rng = random.Random(random_seed)
            keep_cells = sorted(rng.sample(list(self._adata.obs_names), n_cells))

        # Resolve/validate BOTH axes before reading or changing the owner.
        original=self._adata
        if inplace and keep_genes is None and keep_cells is None:return None
        normalized=original._normalize_indices((slice(None) if keep_cells is None else keep_cells,
                                                slice(None) if keep_genes is None else keep_genes))
        if original.isbacked or max_subset_bytes is not None:
            from .matrix_source import _length
            minimum=16*(_length(normalized[0],original.n_obs)+_length(normalized[1],original.n_vars))
            if minimum>maximum:raise MemoryError('subset axis payload exceeds max_subset_bytes before index allocation; use matrix_source().subset(...)')
        rows=_positions(normalized[0],original.n_obs)
        cols=_positions(normalized[1],original.n_vars)
        if original.isbacked or max_subset_bytes is not None:
            selected=copy_subset(original,rows,cols,max_bytes=maximum,block_bytes=block_bytes)
        else:selected=original[rows,cols].copy()
        # Commit only after every read/copy succeeds. A detached child owns no file.
        if inplace:
            if self._owns_file:original.file.close()
            self._adata=selected;self._owns_file=False
            target=self
        else:
            target=H5Data(selected)
        if keep_genes is not None:print(f" [H5Data] Gene subset → {target.n_genes} genes")
        if keep_cells is not None:print(f" [H5Data] Cell subset → {target.n_cells} cells")
        return None if inplace else target

    def _top_expressed_genes(self, n: int, *, max_bytes=256*1024**2, block_bytes=8*1024**2) -> list[str]:
        """Return the *n* genes with the highest mean expression."""
        if "mean_counts" in self._adata.var.columns:
            col = self._adata.var["mean_counts"]
        elif "log1p_mean_counts" in self._adata.var.columns:
            col = self._adata.var["log1p_mean_counts"]
        else:
            # Fallback: sum over all cells (expensive but accurate)
            if self._adata.isbacked:
                from .h5ad_subset import gene_sums
                col=gene_sums(self._adata,max_bytes=max_bytes,block_bytes=block_bytes)
            else:col = np.asarray(self._adata.X.sum(axis=0)).ravel()
        top = np.argsort(col.values if hasattr(col, "values") else col)[::-1][:n]
        return list(self._adata.var_names[top])

    def _top_hv_genes(self, n: int, *, max_bytes=256*1024**2, block_bytes=8*1024**2) -> list[str]:
        """Return the *n* most highly-variable genes, respecting filters."""
        var = self._adata.var

        # Use pre-computed HVG if available
        if "highly_variable" in var.columns:
            hvg = var[var["highly_variable"]].index.tolist()
            if len(hvg) >= n:
                print(f" [H5Data] Using {len(hvg)} pre-computed HVGs")
                return hvg[:n]
            if len(hvg) > 0:
                print(f" [H5Data] Only {len(hvg)} pre-computed HVGs, using fallback")
                return hvg + self._top_expressed_genes(n - len(hvg),max_bytes=max_bytes,block_bytes=block_bytes)

        # respect feature_is_filtered
        if "feature_is_filtered" in var.columns:
            filtered = var[~var["feature_is_filtered"]].index.tolist()
            if len(filtered) >= n:
                # Rank by dispersion-like metric within filtered set
                temp = var.loc[filtered]
                if "pct_dropout_by_counts" in temp.columns:
                    temp = temp.sort_values("pct_dropout_by_counts")
                    return temp.index[:n].tolist()
                return filtered[:n]
            if len(filtered) > 0:
                print(f" [H5Data] Only {len(filtered)} unfiltered genes")
                return filtered + self._top_expressed_genes(n - len(filtered),max_bytes=max_bytes,block_bytes=block_bytes)

        return self._top_expressed_genes(n,max_bytes=max_bytes,block_bytes=block_bytes)

    @property
    def expr_df(self) -> pd.DataFrame:
        """
        The expression matrix as a **genes × cells** DataFrame (rows = genes,
        columns = cells), ready to pass to :class:`~tilesig.renderer.ClusterMapPlotter`.

        .. note::
            AnnData stores data as cells × genes.  This property transposes
            the matrix so that each **row** is one gene / feature.
        """
        X = self._adata.X
        # Transpose: cells × genes → genes × cells
        if _is_sparse(X):
            Xt = X.T  # sparse transpose is cheap (no data copy)
            dense = _densify(Xt)
        else:
            dense = _densify(X).T.copy()

        return pd.DataFrame(
            dense,
            index=self._adata.var_names.copy(),
            columns=self._adata.obs_names.copy(),
        )

    def _expression_selection(self, matrix='X', layer=None, *, require_storage=True):
        """Resolve storage and its own feature metadata without reading values."""
        if matrix not in ('X', 'layer', 'raw'):
            raise ValueError("matrix must be 'X', 'layer' or 'raw'")
        if (matrix == 'layer') != (layer is not None):
            raise ValueError("layer is required exactly when matrix='layer'")
        if self._adata is None:raise ValueError('H5Data is closed')
        a=self._adata
        if a.isbacked and not a.file.is_open:raise ValueError('H5Data backing file is closed')
        if matrix == 'raw':
            if a.raw is None:raise ValueError('AnnData.raw is not available')
            owner=a.raw;storage=owner.X;var=owner.var
        elif matrix == 'layer':
            owner=a;storage=a.layers[layer];var=a.var
        else:owner=a;storage=a.X;var=a.var
        if storage is None and require_storage:raise ValueError(f'{matrix} expression matrix is not available')
        return a,owner,storage,var

    def matrix_source(self, *, matrix='X', layer=None, genes=None, cells=None,
                      block_bytes=8*1024**2, dtype=np.float32):
        """Lazy genes x cells source from explicit X, layer or raw selection.

        Unlike expr_df this never materializes the full backed/sparse X. Close
        the source view independently; closing/replacing H5Data invalidates reads.
        A caller-provided AnnData file remains owned by the caller.

        Select a layer with matrix='layer', layer='counts', or raw with
        matrix='raw'. Raw retains its own var axis. genes/cells accept unique
        IDs or zero-based positions. External storage must remain stable until
        the last read. In-place edits to caller arrays are visible to later
        reads; replacing the selected slot invalidates the source.
        """
        from .matrix_source import MatrixSource, _read_cartesian
        adata,owner,storage,var=self._expression_selection(matrix,layer)
        row_ids=var.index.copy();column_ids=adata.obs_names.copy()
        def token(x):
            group=getattr(x,'group',None)
            if group is not None:return (group.file.filename,group.name,tuple(x.shape),str(x.dtype))
            if hasattr(x,'file') and hasattr(x,'name'):
                return (x.file.filename,x.name,tuple(x.shape),str(x.dtype))
            return id(x)
        identity=token(storage)
        io_report={}
        def check():
            if self._adata is None or self._adata is not adata:raise ValueError('H5Data is closed or replaced')
            if adata.isbacked and not adata.file.is_open:raise ValueError('H5Data backing file is closed')
            try:a,current_owner,current,current_var=self._expression_selection(matrix,layer)
            except (KeyError,ValueError) as e:raise ValueError('selected expression storage was replaced or removed') from e
            if current_owner is not owner or token(current)!=identity or not current_var.index.equals(row_ids) or not adata.obs_names.equals(column_ids):
                raise ValueError('selected expression storage or identifiers were replaced')
        def read(rows,cols):
            check()
            divisor=256 if np.dtype(storage.dtype).itemsize>4 else 128
            return _read_cartesian(storage,cols,rows,sparse_chunk_entries=max(1,int(block_bytes)//divisor),io_report=io_report,dtype=dtype).T
        kind=('backed ' if adata.isbacked else 'in-memory AnnData ')+type(storage).__name__
        source=MatrixSource((len(row_ids),adata.n_obs),read,row_names=row_ids,
                            column_names=column_ids,block_bytes=block_bytes,kind=kind,check_open=check,dtype=dtype)
        source.io_report=io_report
        source.provenance={'matrix':matrix,'layer':layer,'source':getattr(self,'_source','AnnData object'),
                           'orientation':'features x cells','storage':type(storage).__name__,
                           'backed_owner':bool(adata.isbacked),'block_dtype':str(source.dtype)}
        if genes is not None or cells is not None:
            from .object_ops import select_indices
            source=source.subset(select_indices(genes,source.index),select_indices(cells,source.columns))
        return source

    # ── metadata helpers ----------------------------------------------------

    def aggregate_groups(self, groupby, *, matrix='X', layer=None, genes=None,
                         cells=None, block_bytes=8*1024**2, dtype=np.float64, **kwargs):
        """Blockwise means/detection fractions; groupby is an obs key or labels."""
        from .single_cell import aggregate_groups
        groups=self.obs(groupby) if isinstance(groupby,str) else groupby
        source=self.matrix_source(matrix=matrix,layer=layer,genes=genes,cells=cells,block_bytes=block_bytes,dtype=dtype)
        return aggregate_groups(source,groups,**kwargs)

    def cell_graph(self, key, *, max_bytes=256*1024**2):
        """Return a budgeted CSR copy of an existing observation graph."""
        from .single_cell import cell_graph
        if self._adata is None:raise ValueError('H5Data is closed')
        if self._adata.isbacked and not self._adata.file.is_open:raise ValueError('H5Data backing file is closed')
        return cell_graph(self._adata,key,max_bytes=max_bytes)

    def cluster_cells(self, *, graph_key=None, embedding_key=None, **kwargs):
        """Explicit graph/embedding selection; return labels without editing obs."""
        from .single_cell import cluster_cells
        if (graph_key is None)==(embedding_key is None):raise ValueError('supply exactly one of graph_key or embedding_key')
        if self._adata is None:raise ValueError('H5Data is closed')
        if self._adata.isbacked and not self._adata.file.is_open:raise ValueError('H5Data backing file is closed')
        if 'cell_ids' in kwargs:raise TypeError('cell_ids are supplied by AnnData.obs_names')
        if graph_key is not None:
            if graph_key not in self._adata.obsp:raise KeyError(f'graph {graph_key!r} not in AnnData.obsp')
            graph=self._adata.obsp[graph_key]
            result=cluster_cells(graph,cell_ids=self._adata.obs_names,**kwargs)
        else:
            if embedding_key not in self._adata.obsm:raise KeyError(embedding_key)
            result=cluster_cells(embedding=self._adata.obsm[embedding_key],cell_ids=self._adata.obs_names,**kwargs)
        result.report.update(graph_key=graph_key,embedding_key=embedding_key)
        return result

    def obs(self, column: str | list[str] | None = None) -> pd.DataFrame | pd.Series:
        """
        Return observation (cell) metadata.

        Parameters
        ----------
        column : str or list of str, optional
            One or more column names from :attr:`obs_columns`.  If None,
            the full ``DataFrame`` is returned.

        Returns
        -------
        pd.DataFrame or pd.Series
        """
        if column is None:
            return self._adata.obs.copy()
        return self._adata.obs[column].copy()

    def var(self, column: str | list[str] | None = None, *, matrix='X', layer=None) -> pd.DataFrame | pd.Series:
        """
        Return variable (gene) metadata.

        Parameters
        ----------
        column : str or list of str, optional
            One or more column names from :attr:`var_columns`.  If None,
            the full ``DataFrame`` is returned.

        Returns
        -------
        pd.DataFrame or pd.Series
        """
        _,_,_,metadata=self._expression_selection(matrix,layer,require_storage=False)
        if column is None:return metadata.copy()
        return metadata[column].copy()

    @property
    def obs_columns(self) -> list[str]:
        """Column names of observation metadata."""
        return list(self._adata.obs.columns)

    @property
    def var_columns(self) -> list[str]:
        """Column names of variable / gene metadata."""
        return list(self._adata.var.columns)

    # ── annotation factories ------------------------------------------------

    def obs_annotation(
        self,
        column: str,
        colors: dict | None = None,
        palette_key: str | None = None,
        **kwargs,
    ) -> SimpleAnnotation:
        """
        Create a :class:`~tilesig.annotation.SimpleAnnotation` from an
        ``obs`` (cell metadata) column.  The annotation is aligned to **columns**
        of the heatmap (cells / samples); use ``side="top"`` or ``side="bottom"``.

        Parameters
        ----------
        column : str
            Name of an ``obs`` column (e.g. ``"cell_type"``, ``"batch"``).
        colors : dict, optional
            Manual colour mapping ``{category: hex_or_name}``.
        palette_key : str, optional
            Key in ``adata.uns`` that holds a colour mapping (e.g.
            ``"cell_type_colors"``).  The value must be a list or array of
            hex colour strings aligned to the categories in ``column``.
            Ignored when *colors* is given explicitly.
        **kwargs
            Passed through to :class:`~tilesig.annotation.SimpleAnnotation`
            (e.g. ``side``, ``height``, ``fontsize``, ``label``, ``cmap``).

        Returns
        -------
        SimpleAnnotation
        """
        _require_anndata()

        if column not in self._adata.obs.columns:
            raise KeyError(
                f"Column {column!r} not found in obs. "
                f"Available: {list(self._adata.obs.columns)}"
            )

        data = self._adata.obs[[column]]

        # Resolve colours
        if colors is None and palette_key is not None:
            colors = self._uns_palette(palette_key, column)

        if colors is None:
            # Try well-known uns patterns
            for key in (f"{column}_colors", f"{column}_colour", f"{column}_color"):
                colors = self._uns_palette(key, column)
                if colors:
                    break

        # default label
        kwargs.setdefault("label", column)

        return SimpleAnnotation(df=data, colors=colors or {}, **kwargs)

    def var_annotation(
        self,
        column: str,
        colors: dict | None = None,
        palette_key: str | None = None,
        *,
        matrix='X',
        layer=None,
        **kwargs,
    ) -> SimpleAnnotation:
        """
        Create a :class:`~tilesig.annotation.SimpleAnnotation` from a
        ``var`` (gene metadata) column.  The annotation is aligned to **rows**
        of the heatmap (genes); use ``side="left"`` or ``side="right"``.

        Parameters
        ----------
        column : str
            Name of a ``var`` column (e.g. ``"feature_biotype"``).
        colors : dict, optional
            Manual colour mapping ``{category: hex_or_name}``.
        palette_key : str, optional
            Key in ``adata.uns`` that holds a colour mapping.
        **kwargs
            Passed through to :class:`~tilesig.annotation.SimpleAnnotation`.

        Returns
        -------
        SimpleAnnotation
        """
        _require_anndata()

        metadata=self.var(matrix=matrix,layer=layer)
        if column not in metadata.columns:
            raise KeyError(
                f"Column {column!r} not found in var. "
                f"Available: {list(metadata.columns)}"
            )

        data = metadata[[column]]

        if colors is None and palette_key is not None:
            colors = self._uns_palette(palette_key, column)

        kwargs.setdefault("label", column)

        return SimpleAnnotation(df=data, colors=colors or {}, **kwargs)

    def _uns_palette(
        self, uns_key: str, column: str | None = None
    ) -> dict[str, str] | None:
        """Extract a colour palette from ``adata.uns[uns_key]``."""
        if self._adata is None or uns_key not in self._adata.uns:
            return None
        raw = self._adata.uns[uns_key]
        if isinstance(raw, dict):
            return raw  # already a mapping
        if isinstance(raw, (list, np.ndarray)):
            # Array aligned to categories in obs[column]
            if column is not None and column in self._adata.obs.columns:
                cats = (
                    self._adata.obs[column]
                    .dtype.categories.tolist()
                    if hasattr(self._adata.obs[column].dtype, "categories")
                    else sorted(self._adata.obs[column].unique())
                )
                if len(cats) == len(raw):
                    return dict(zip(cats, raw))
        return None

    # ── obsm embeddings -----------------------------------------------------

    @property
    def obsm_keys(self) -> list[str]:
        """Keys in ``adata.obsm`` (dimensionality reductions)."""
        return list(self._adata.obsm.keys()) if self._adata.obsm is not None else []

    def obsm(self, key: str) -> pd.DataFrame:
        """
        Return an embedding from ``adata.obsm`` as a DataFrame.

        Parameters
        ----------
        key : str
            e.g. ``"X_pca"``, ``"X_umap"``.

        Returns
        -------
        pd.DataFrame
            Indexed by cell names.
        """
        if key not in self._adata.obsm:
            raise KeyError(f"Key {key!r} not found in obsm: {self.obsm_keys}")
        mat = self._adata.obsm[key]
        cols = [f"{key}_{i+1}" for i in range(mat.shape[1])]
        return pd.DataFrame(mat, index=self._adata.obs_names.copy(), columns=cols)

    # ── internal copies -----------------------------------------------------

    def _copy(self) -> H5Data:
        """Return a new H5Data wrapping a copy of the current AnnData."""
        return self.subset(inplace=False) if self._adata is not None else H5Data()

    def __repr__(self) -> str:
        src = getattr(self, "_source", "?")
        return f"<H5Data {src}  cells={self.n_cells}  genes={self.n_genes}>"

    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.close()


# ---------------------------------------------------------------------------
# top-level convenience
# ---------------------------------------------------------------------------

def read_h5ad(
    path: str | Path,
    *,
    n_cells: int | None = None,
    n_genes: int | None = None,
    hv_genes: int | None = None,
    backed: str | None = None,
) -> H5Data:
    """
    Convenience: read an h5ad file and return a pre-subsetted :class:`H5Data`.

    Parameters
    ----------
    path : str or Path
        Path to the ``.h5ad`` file.
    n_cells : int, optional
        Randomly sample this many cells.
    n_genes : int, optional
        Keep the top *n_genes* by mean expression.
    hv_genes : int, optional
        Keep the top *hv_genes* highly-variable genes.
    backed : str or None
        If ``"r"``, open in backed mode (on-demand HDF5). Effective selections
        return a detached in-memory subset, under the256MiB default copy budget;
        opening without an effective selection retains backed mode.

    Returns
    -------
    H5Data
    """
    ds = H5Data(path, backed=backed)
    try:
        if any(x is not None for x in (n_cells, n_genes, hv_genes)):
            ds.subset(n_cells=n_cells, n_genes=n_genes, hv_genes=hv_genes, inplace=True)
    except BaseException:
        ds.close()
        raise
    return ds
