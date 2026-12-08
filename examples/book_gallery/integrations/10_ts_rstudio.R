# Run from RStudio with reticulate bound to an environment containing TileSig.
set.seed(42)
row_groups <- rep(c("Oscillating", "Rising", "Settling"), each = 200L)
column_groups <- rep(paste("Shift", LETTERS[1:4]), each = 800L)
time <- seq(0, 1, length.out = length(column_groups))
profiles <- rbind(sin(6 * pi * time), 2 * time - 1, exp(-5 * time))
readings <- profiles[match(row_groups, unique(row_groups)), ] +
  matrix(rnorm(length(row_groups) * length(time), sd = 0.2), nrow = length(row_groups))

rgb <- reticulate::py_run_string("
import numpy as np
import tilesig as ts
from matplotlib.figure import Figure

plot = ts.Heatmap(
    r.readings.astype(np.float32), row_split=r.row_groups, column_split=r.column_groups,
    cluster_dendrogram=False, render_backend='cpu_tiled',
)
rgb = np.asarray(plot.to_matplotlib(ax=Figure().add_subplot()).image.get_array())
", local = TRUE)$rgb

# Draw the RGB array on the active R graphics device.
grid::grid.newpage()
grid::grid.raster(rgb / 255)
