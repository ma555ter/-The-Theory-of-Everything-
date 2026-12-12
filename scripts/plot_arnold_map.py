import os
import matplotlib
if os.environ.get("MPLBACKEND") is None:
matplotlib.use("Agg")
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.colors import LogNorm
from matplotlib.lines import Line2D
def plot_fractional_plateaus(csv_path="arnold_map.csv", period=256):
df = pd.read_csv(csv_path)
pivot_fprec   = df.pivot(index="eps_shift", columns="theta_deg", values="f_prec_norm").sort_index(ascending=False)
pivot_plateau = df.pivot(index="eps_shift", columns="theta_deg", values="plateau_id").sort_index(ascending=False)
thetas   = pivot_fprec.columns.values
shifts   = pivot_fprec.index.values
eps_vals = [1.0 / (1 << int(s)) for s in shifts]
Z_freq_safe = np.clip(pivot_fprec.values, 1e-5, None)
Z_plat      = pivot_plateau.values
fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(15, 10), sharex=True,
gridspec_kw={"height_ratios": [1.45, 1]})
im = ax1.pcolormesh(thetas, np.arange(len(shifts)), Z_freq_safe,
shading="nearest", cmap="magma", norm=LogNorm(vmin=1e-4, vmax=0.5))
cbar = fig.colorbar(im, ax=ax1, pad=0.015)
cbar.set_label("f_prec / f_0 (log)")
X_grid, Y_grid = np.meshgrid(thetas, np.arange(len(shifts)))
plateau_styles = [
(1, "#00f5d4", "Plateau 0/1"),
(2, "#fee440", "Plateau 1/4"),
(3, "#00bbf9", "Plateau 1/3"),
(4, "#ff006e", "Plateau 1/2")
]
legend_handles = []
for pid, color, label in plateau_styles:
mask = (Z_plat == pid).astype(float)
if np.any(mask > 0):
ax1.contour(X_grid, Y_grid, mask, levels=[0.5], colors=color, linewidths=1.5)
legend_handles.append(Line2D([0], [0], color=color, lw=2, label=label))
if legend_handles:
ax1.legend(handles=legend_handles, loc="upper right", facecolor="#1a1a2e",
edgecolor="white", labelcolor="white", fontsize=9)
ytick_idx = np.arange(0, len(shifts), 2)
ax1.set_yticks(ytick_idx)
ax1.set_yticklabels([f"2^-{int(shifts[i])} ({eps_vals[i]:.5f})" for i in ytick_idx])
ax1.set_ylabel("Transfer coeff eps")
ax1.set_title(f"Arnold Tongues Map (T = {period})")
for s, col in [(10, "#457b9d"), (5, "#2a9d8f"), (2, "#e63946")]:
if s in pivot_fprec.index:
ax2.plot(thetas, pivot_fprec.loc[s].values, color=col, lw=1.4, label=f"s={s}")
ax2.set_xlabel("Step angle theta (deg)")
ax2.set_ylabel("f_prec / f_0")
ax2.set_xlim(thetas.min(), thetas.max())
ax2.set_ylim(-0.02, 0.54)
ax2.legend(loc="upper left", ncol=3, fontsize=9)
ax2.grid(True, alpha=0.25)
plt.tight_layout()
plt.savefig("arnold_fractional_plateaus.png", dpi=250)
if name == "main":
plot_fractional_plateaus()
