import sys, os, time, io, webbrowser, tempfile
import tkinter as tk
from tkinter import ttk, messagebox
from pathlib import Path

current_dir = Path(__file__).resolve().parent
for parent in [current_dir] + list(current_dir.parents):
    candidate = parent / "src"
    if candidate.exists() and candidate.is_dir():
        sys.path.insert(0, str(candidate))
        break

import pandas as pd
import numpy as np
from tilesig.renderer import ClusterMapPlotter
from tilesig.config import HeatmapConfig
from tilesig.options import ht_opt
from tilesig.annotation import SimpleAnnotation, ExpressionAnnotation


class HeatmapApp:
    def __init__(self, root):
        self.root = root
        root.title("Complex Heatmap App")
        root.geometry("1100x750")
        root.minsize(900, 600)

        # Data state
        self.df = None
        self.meta = None
        self.annotations = None
        self.cmap = None
        self.data_loaded = False

        # Build UI
        self._build_ui()

    # ─── UI ──────────────────────────────────────────────────────────────

    def _build_ui(self):
        main = ttk.PanedWindow(self.root, orient=tk.HORIZONTAL)
        main.pack(fill=tk.BOTH, expand=True)

        # ── Left: controls ──
        left = ttk.Frame(main, width=340, padding=8)
        main.add(left, weight=0)

        canvas = tk.Canvas(left, width=340, highlightthickness=0)
        scrollbar = ttk.Scrollbar(left, orient=tk.VERTICAL, command=canvas.yview)
        scroll_frame = ttk.Frame(canvas)
        scroll_frame.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.create_window((0, 0), window=scroll_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)
        canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self._bind_mousewheel(canvas)

        f = scroll_frame
        row = 0

        # Data source
        ttk.Label(f, text="Data Source", font=("", 12, "bold")).grid(row=row, column=0, columnspan=2, sticky="w", pady=(0, 4))
        row += 1
        self.data_var = tk.StringVar(value="singlecell")
        ttk.Radiobutton(f, text="Single-cell (combined_expr.parquet)", variable=self.data_var, value="singlecell").grid(row=row, column=0, columnspan=2, sticky="w")
        row += 1
        ttk.Radiobutton(f, text="SCLC (sclc.txt)", variable=self.data_var, value="sclc").grid(row=row, column=0, columnspan=2, sticky="w")
        row += 1
        ttk.Separator(f, orient=tk.HORIZONTAL).grid(row=row, column=0, columnspan=2, sticky="ew", pady=6)
        row += 1

        # Load + mode
        ttk.Label(f, text="Mode", font=("", 12, "bold")).grid(row=row, column=0, columnspan=2, sticky="w")
        row += 1
        self.full_data_var = tk.BooleanVar(value=False)
        ttk.Checkbutton(f, text="Full data (no gene filter)", variable=self.full_data_var).grid(row=row, column=0, columnspan=2, sticky="w")
        row += 1
        self.load_btn = ttk.Button(f, text="Load Data", command=self._load_data)
        self.load_btn.grid(row=row, column=0, columnspan=2, pady=4)
        self.loaded_lbl = ttk.Label(f, text="", foreground="gray")
        self.loaded_lbl.grid(row=row + 1, column=0, columnspan=2, sticky="w")
        row += 2
        ttk.Separator(f, orient=tk.HORIZONTAL).grid(row=row, column=0, columnspan=2, sticky="ew", pady=6)
        row += 1

        # ── Clustering ──
        ttk.Label(f, text="Clustering", font=("", 12, "bold")).grid(row=row, column=0, columnspan=2, sticky="w")
        row += 1

        self.method_var = tk.StringVar(value="pca_kmeans")
        ttk.Label(f, text="Method:").grid(row=row, column=0, sticky="w")
        ttk.Combobox(f, textvariable=self.method_var, width=20, state="readonly",
                     values=["pca_kmeans", "kmeans", "ward", "average", "single",
                             "ward_dynamic", "average_dynamic", "single_dynamic"]).grid(row=row, column=1, sticky="ew")
        row += 1

        self.zscore_var = tk.BooleanVar(value=True)
        ttk.Checkbutton(f, text="z-score normalization", variable=self.zscore_var).grid(row=row, column=0, columnspan=2, sticky="w")
        row += 1

        self.clip_var = tk.DoubleVar(value=1.0)
        ttk.Label(f, text="z-clip percentile:").grid(row=row, column=0, sticky="w")
        ttk.Scale(f, from_=0, to=10, variable=self.clip_var, orient=tk.HORIZONTAL, length=140).grid(row=row, column=1, sticky="ew")
        self.clip_lbl = ttk.Label(f, text="1%", width=4)
        self.clip_lbl.grid(row=row, column=1, sticky="e")
        self.clip_var.trace_add("write", lambda *_: self.clip_lbl.config(text=f"{self.clip_var.get():.0f}%"))
        row += 1

        ttk.Label(f, text="row_split:").grid(row=row, column=0, sticky="w")
        self.row_split_var = tk.IntVar(value=4)
        ttk.Scale(f, from_=1, to=15, variable=self.row_split_var, orient=tk.HORIZONTAL, length=140).grid(row=row, column=1, sticky="ew")
        ttk.Label(f, textvariable=self.row_split_var, width=3).grid(row=row, column=1, sticky="e")
        row += 1

        ttk.Label(f, text="col_split:").grid(row=row, column=0, sticky="w")
        self.col_split_var = tk.IntVar(value=4)
        ttk.Scale(f, from_=1, to=15, variable=self.col_split_var, orient=tk.HORIZONTAL, length=140).grid(row=row, column=1, sticky="ew")
        ttk.Label(f, textvariable=self.col_split_var, width=3).grid(row=row, column=1, sticky="e")
        row += 1

        ttk.Label(f, text="dendro_power:").grid(row=row, column=0, sticky="w")
        self.dendro_power_var = tk.DoubleVar(value=0.6)
        ttk.Scale(f, from_=0.0, to=1.0, variable=self.dendro_power_var, orient=tk.HORIZONTAL, length=140).grid(row=row, column=1, sticky="ew")
        ttk.Label(f, textvariable=self.dendro_power_var, width=4).grid(row=row, column=1, sticky="e")
        row += 1
        ttk.Separator(f, orient=tk.HORIZONTAL).grid(row=row, column=0, columnspan=2, sticky="ew", pady=6)
        row += 1

        # ── Compression ──
        ttk.Label(f, text="Compression", font=("", 12, "bold")).grid(row=row, column=0, columnspan=2, sticky="w")
        row += 1

        ttk.Label(f, text="row_compression:").grid(row=row, column=0, sticky="w")
        self.row_comp_var = tk.IntVar(value=1)
        ttk.Scale(f, from_=1, to=50, variable=self.row_comp_var, orient=tk.HORIZONTAL, length=140).grid(row=row, column=1, sticky="ew")
        ttk.Label(f, textvariable=self.row_comp_var, width=3).grid(row=row, column=1, sticky="e")
        row += 1

        ttk.Label(f, text="col_compression:").grid(row=row, column=0, sticky="w")
        self.col_comp_var = tk.IntVar(value=1)
        ttk.Scale(f, from_=1, to=50, variable=self.col_comp_var, orient=tk.HORIZONTAL, length=140).grid(row=row, column=1, sticky="ew")
        ttk.Label(f, textvariable=self.col_comp_var, width=3).grid(row=row, column=1, sticky="e")
        row += 1

        self.rasterized_var = tk.BooleanVar(value=True)
        ttk.Checkbutton(f, text="Rasterized (PNG blocks)", variable=self.rasterized_var).grid(row=row, column=0, columnspan=2, sticky="w")
        row += 1
        ttk.Separator(f, orient=tk.HORIZONTAL).grid(row=row, column=0, columnspan=2, sticky="ew", pady=6)
        row += 1

        # ── Display ──
        ttk.Label(f, text="Display", font=("", 12, "bold")).grid(row=row, column=0, columnspan=2, sticky="w")
        row += 1

        ttk.Label(f,text="Appearance:").grid(row=row,column=0,sticky="w")
        self.appearance_var=tk.StringVar(value="ComplexHeatmap")
        appearance=ttk.Combobox(f,textvariable=self.appearance_var,values=["ComplexHeatmap","Original"],state="readonly",width=18)
        appearance.grid(row=row,column=1,sticky="ew")
        appearance.bind("<<ComboboxSelected>>",self._update_size_controls)
        row+=1
        self.physical_size_var=tk.BooleanVar(value=True)
        self.physical_size_check=ttk.Checkbutton(f,text="Size in millimetres",variable=self.physical_size_var,command=self._update_size_controls)
        self.physical_size_check.grid(row=row,column=0,columnspan=2,sticky="w")
        row+=1
        ttk.Label(f,text="Body width (mm):").grid(row=row,column=0,sticky="w")
        self.width_mm_var=tk.DoubleVar(value=180)
        self.width_mm_input=ttk.Spinbox(f,from_=20,to=500,increment=10,textvariable=self.width_mm_var,width=8)
        self.width_mm_input.grid(row=row,column=1,sticky="w")
        row+=1
        ttk.Label(f,text="Resolution (DPI):").grid(row=row,column=0,sticky="w")
        self.dpi_var=tk.IntVar(value=300)
        ttk.Spinbox(f,from_=72,to=600,increment=25,textvariable=self.dpi_var,width=8).grid(row=row,column=1,sticky="w")
        row+=1

        self.show_rownames_var = tk.BooleanVar(value=True)
        ttk.Checkbutton(f, text="Show row names", variable=self.show_rownames_var).grid(row=row, column=0, columnspan=2, sticky="w")
        row += 1

        self.show_colnames_var = tk.BooleanVar(value=True)
        ttk.Checkbutton(f, text="Show col names", variable=self.show_colnames_var).grid(row=row, column=0, columnspan=2, sticky="w")
        row += 1

        ttk.Label(f, text="Body width (pixels):").grid(row=row, column=0, sticky="w")
        self.width_var = tk.IntVar(value=3000)
        self.width_scale=ttk.Scale(f,from_=1000,to=6000,variable=self.width_var,orient=tk.HORIZONTAL,length=140)
        self.width_scale.grid(row=row,column=1,sticky="ew")
        ttk.Label(f, textvariable=self.width_var, width=5).grid(row=row, column=1, sticky="e")
        row += 1

        self._update_size_controls()

        self.show_dendro_var = tk.BooleanVar(value=True)
        ttk.Checkbutton(f, text="Show dendrograms", variable=self.show_dendro_var).grid(row=row, column=0, columnspan=2, sticky="w")
        row += 1
        ttk.Separator(f, orient=tk.HORIZONTAL).grid(row=row, column=0, columnspan=2, sticky="ew", pady=6)
        row += 1

        # ── Random / KMeans ──
        ttk.Label(f, text="KMeans / Random", font=("", 12, "bold")).grid(row=row, column=0, columnspan=2, sticky="w")
        row += 1

        ttk.Label(f, text="random_state:").grid(row=row, column=0, sticky="w")
        self.seed_var = tk.IntVar(value=42)
        ttk.Spinbox(f, from_=0, to=9999, textvariable=self.seed_var, width=6).grid(row=row, column=1, sticky="w")
        row += 1

        ttk.Label(f, text="batch_size:").grid(row=row, column=0, sticky="w")
        self.batch_var = tk.StringVar(value="auto")
        ttk.Combobox(f, textvariable=self.batch_var, width=8, state="readonly",
                     values=["auto", "128", "256", "512", "1024", "4096"]).grid(row=row, column=1, sticky="w")
        row += 1

        ttk.Label(f, text="n_init:").grid(row=row, column=0, sticky="w")
        self.n_init_var = tk.IntVar(value=1)
        ttk.Spinbox(f, from_=1, to=10, textvariable=self.n_init_var, width=6).grid(row=row, column=1, sticky="w")
        row += 1

        # ── Generate ──
        ttk.Separator(f, orient=tk.HORIZONTAL).grid(row=row, column=0, columnspan=2, sticky="ew", pady=6)
        row += 1
        self.gen_btn = ttk.Button(f, text="Generate Heatmap", command=self._generate, style="Accent.TButton")
        self.gen_btn.grid(row=row, column=0, columnspan=2, pady=10, ipady=4)
        row += 1
        self.status_lbl = ttk.Label(f, text="", wraplength=320)
        self.status_lbl.grid(row=row, column=0, columnspan=2, sticky="w")
        row += 1
        self.time_lbl = ttk.Label(f, text="", foreground="gray")
        self.time_lbl.grid(row=row, column=0, columnspan=2, sticky="w")

        # ── Right: output area ──
        right = ttk.Frame(main, padding=8)
        main.add(right, weight=1)

        ttk.Label(right, text="Output will open in your browser after generation.",
                  font=("", 10), foreground="gray").pack(anchor="n")
        self.info_text = tk.Text(right, height=15, wrap=tk.WORD, state=tk.DISABLED, font=("Consolas", 9))
        self.info_text.pack(fill=tk.BOTH, expand=True)

        # Style
        style = ttk.Style()
        style.configure("Accent.TButton", font=("", 11, "bold"), foreground="#ffffff", background="#2a6d9a")

    def _update_size_controls(self,*_):
        original=self.appearance_var.get()=="Original"
        if original:self.physical_size_var.set(False)
        physical=self.physical_size_var.get()
        self.physical_size_check.configure(state="disabled" if original else "normal")
        self.width_scale.configure(state="disabled" if physical else "normal")
        self.width_mm_input.configure(state="normal" if physical else "disabled")

    def _appearance_options(self):
        original=self.appearance_var.get()=="Original"
        options=dict(style="legacy" if original else "complexheatmap",dpi=self.dpi_var.get())
        if self.physical_size_var.get() and not original:options['width_mm']=self.width_mm_var.get()
        else:options['output_width']=self.width_var.get()
        if original:options.update(row_fontsize=10,col_fontsize=9,legend_fontsize=12,scoring_fontsize=12)
        return options

    def _plot_config(self):
        """Bind existing GUI controls to the same native config as Python/YAML.

        Kept separate from widgets, file I/O and browser opening so bindings can
        be verified headlessly. False/zero are values, not missing settings.
        """
        batch=self.batch_var.get()
        options=dict(
            col_split=self.col_split_var.get(),row_split=self.row_split_var.get(),
            cluster_method=self.method_var.get(),z_score=self.zscore_var.get(),
            z_clip_percentile=self.clip_var.get(),
            row_compression=self.row_comp_var.get(),col_compression=self.col_comp_var.get(),
            rasterized=self.rasterized_var.get(),
            row_dendro=self.show_dendro_var.get(),col_dendro=self.show_dendro_var.get(),
            dendro_power=self.dendro_power_var.get(),
            show_rownames=self.show_rownames_var.get(),show_colnames=self.show_colnames_var.get(),
            **self._appearance_options(),random_state=self.seed_var.get(),
            kmeans_batch_size=None if batch=='auto' else int(batch),kmeans_n_init=self.n_init_var.get())
        # Preserve the old kwargs path for visual settings without GUI widgets.
        # Explicit widget choices still take precedence over the current context.
        return HeatmapConfig(**{**ht_opt(),**options})

    def _bind_mousewheel(self, canvas):
        def handler(e):
            canvas.yview_scroll(-1 * (e.delta // 120), "units")
        canvas.bind_all("<MouseWheel>", handler)

    # ─── Data Loading ─────────────────────────────────────────────────────

    def _load_data(self):
        project_root = current_dir.parent
        self.data_loaded = False
        self.df = self.meta = self.annotations = self.cmap = None
        try:
            if self.data_var.get() == "singlecell":
                df = pd.read_parquet(project_root / 'data' / 'combined_expr.parquet', engine='pyarrow')
                df = df.select_dtypes(include=[np.number])
                df = df.dropna(how='all', axis=0).dropna(how='all', axis=1).fillna(0)
                meta = pd.read_csv(project_root / 'data' / 'meta.tsv', sep='\t', index_col='sample_id')
                meta = meta.reindex(df.columns)
                from matplotlib.colors import LinearSegmentedColormap
                cmap = LinearSegmentedColormap.from_list("bwr", [(0,0,0.54), (1,1,1), (0.86,0.08,0.24)], N=256)
                annotations = [
                    SimpleAnnotation(df=meta[['histology']], label="Histology", side="top", height=18, fontsize=9),
                    SimpleAnnotation(df=meta[['cell_type']], label="Cell Type", side="top", height=16, fontsize=9),
                    ExpressionAnnotation(agg="mean", label="MeanExpr", side="right", height=24, fontsize=9, plot_color="steelblue"),
                    ExpressionAnnotation(agg="median", label="MaxExpr", side="bottom", height=24, fontsize=9, plot_color="#555555"),
                ]
                self.df = df; self.meta = meta; self.annotations = annotations; self.cmap = cmap
                self.loaded_lbl.config(text=f"✓ Single-cell: {df.shape[0]}g × {df.shape[1]}c", foreground="green")

            else:  # sclc
                df = pd.read_csv(project_root / 'data' / 'sclc.txt', sep='\t', index_col=0)
                df.index = df.index.astype(str).str.strip()
                df.columns = df.columns.str.strip().str.replace('"', '', regex=False)
                for col in df.select_dtypes(include=['object']).columns:
                    df[col] = df[col].astype(str).str.replace('"', '', regex=False).str.strip()
                garbage = ['UNIT_ID', 'GeneName', 'GeneAccession', 'EntrezID',
                           'Chromosome', 'Cytoband', 'Start', 'Stop', 'Strand',
                           'CrossHybridization', 'ProbesetType']
                df = df.drop(columns=garbage, errors='ignore')
                annot_df = pd.read_csv(project_root / 'data' / 'annotation.txt', sep='\t', index_col=0)
                common = annot_df.index.intersection(df.columns)
                annot_df = annot_df.loc[common]

                if not self.full_data_var.get():
                    genes = pd.read_csv(project_root / 'data' / 'genes.txt', sep='\t')
                    genes.columns = genes.columns.str.strip()
                    gene_set = set(genes['Symbol'].dropna().unique())
                    if 'GeneSymbol' in df.columns:
                        df = df[df['GeneSymbol'].isin(gene_set)]
                    else:
                        df = df.loc[df.index.intersection(gene_set)]

                napy_colors = {'ASCL1': '#E41A1C', 'NEUROD1': '#377EB8', 'POU2F3': '#4DAF4A', 'YAP1': '#984EA3'}
                emt_colors = {'Epithelial': '#1a9850', 'Epithelial-Mesenchymal': '#fee08b', 'Mesenchymal': '#d73027'}
                import matplotlib.colors as mcolors
                cmap = mcolors.LinearSegmentedColormap.from_list(
                    "sclc", [(0,0,0.54), (0.27,0.51,0.71), (1,1,1), (0.86,0.2,0.2), (0.55,0,0)], N=256)
                annotations = [
                    SimpleAnnotation(df=annot_df[['NAPY']], label="SCLC Subtype", colors=napy_colors, side="top", height=26, fontsize=12, element_border=True, element_border_color="#444", element_border_width=0.3),
                    SimpleAnnotation(df=annot_df[['EMT']], label="EMT Status", colors=emt_colors, side="top", height=22, fontsize=12, element_border=True, element_border_color="#444", element_border_width=0.3),
                    ExpressionAnnotation(agg="mean", label="MeanExpr", side="right", height=30, fontsize=11, plot_color="steelblue", background_color="#f0f0f0", show_border=True),
                    ExpressionAnnotation(agg="max", label="MaxExpr", side="bottom", height=26, fontsize=11, plot_color="#555555", background_color="#f0f0f0", show_border=True),
                ]
                self.df = df; self.meta = annot_df; self.annotations = annotations; self.cmap = cmap
                self.loaded_lbl.config(text=f"✓ SCLC: {df.shape[0]}g × {df.shape[1]}c", foreground="green")

            self.data_loaded = True
        except Exception as e:
            messagebox.showerror("Load Error", str(e))
            self.loaded_lbl.config(text="✗ Load failed", foreground="red")

    # ─── Generate ──────────────────────────────────────────────────────────

    def _generate(self):
        if not self.data_loaded:
            messagebox.showinfo("No data", "Load data first!")
            return

        self.gen_btn.config(state=tk.DISABLED, text="Generating...")
        self.status_lbl.config(text="")
        self.time_lbl.config(text="")
        self.root.update()

        try:
            label = f"{self.data_var.get()}_{self.method_var.get()}"
            out_dir = current_dir / "output"
            out_dir.mkdir(parents=True, exist_ok=True)
            out_path = out_dir / f"app_{label}.svg"

            cm = ClusterMapPlotter(
                df=self.df,
                annotations=self.annotations,
                config=self._plot_config(),
            )

            t0 = time.perf_counter()
            cm.save(str(out_path))
            total = time.perf_counter() - t0

            webbrowser.open(str(out_path.resolve()))

            self.status_lbl.config(text=f"✓ Saved: {out_path.name}", foreground="green")
            self.time_lbl.config(text=f"⏱ {total:.3f}s  |  {out_path.stat().st_size / 1024:.0f} KB")

            # Log to text area
            self.info_text.config(state=tk.NORMAL)
            self.info_text.insert(tk.END,
                f"[{time.strftime('%H:%M:%S')}] {label}  {total:.3f}s  {out_path.stat().st_size // 1024}KB\n")
            self.info_text.see(tk.END)
            self.info_text.config(state=tk.DISABLED)

        except Exception as e:
            import traceback
            traceback.print_exc()
            messagebox.showerror("Generation Error", str(e))
            self.status_lbl.config(text="✗ Failed", foreground="red")
        finally:
            self.gen_btn.config(state=tk.NORMAL, text="Generate Heatmap")


if __name__ == "__main__":
    root = tk.Tk()
    app = HeatmapApp(root)
    root.mainloop()
