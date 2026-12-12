import os
import matplotlib
if os.environ.get("MPLBACKEND") is None:
    matplotlib.use("Agg")
import numpy as np
import matplotlib.pyplot as plt

def limit_amp(z, r_max):
    mag = abs(z)
    return (z / mag) * (r_max * np.tanh(mag / r_max)) if mag > 0 else z

def generate_phase_and_waveform(out_dir="docs/images"):
    os.makedirs(out_dir, exist_ok=True)
    T, r, theta_deg, eps, delta, r_max, cycles = 24, 1.18, 15.0, 0.04, 0.95, 5.0, 20
    half_T = T // 2
    alpha = r * np.exp(1j * np.radians(theta_deg))
    state, invariant = complex(1.0, 0.0), complex(0.0, 0.0)

    babylon_segs, armageddon_segs = [], []
    inv_nodes, sync_nodes = [], [state]
    curr_seg = [state]
    z_mags, inv_mags = [abs(state)], [abs(invariant)]

    for tick in range(1, T * cycles + 1):
        pos = tick % T
        if pos == 0:
            curr_seg.append(state)
            armageddon_segs.append(np.array(curr_seg))
            invariant = limit_amp(delta * invariant + eps * state, r_max * 0.5)
            state = -1j * state.conjugate() + invariant
            sync_nodes.append(state)
            curr_seg = [state]
        elif pos == half_T:
            curr_seg.append(state)
            babylon_segs.append(np.array(curr_seg))
            state = -1j * state.conjugate()
            inv_nodes.append(state)
            curr_seg = [state]
        elif pos < half_T:
            state = limit_amp(state * alpha + invariant * 0.1, r_max)
            curr_seg.append(state)
        else:
            state = (state - invariant * 0.1) / alpha
            curr_seg.append(state)

        z_mags.append(abs(state))
        inv_mags.append(abs(invariant))

    # 1. Фазовый портрет аттрактора
    fig, ax = plt.subplots(figsize=(7.5, 7.5))
    for i, seg in enumerate(babylon_segs):
        ax.plot(seg.real, seg.imag, color="#e63946", alpha=0.6, lw=1.3,
                label="Babylon (экспансия)" if i == 0 else "")
    for i, seg in enumerate(armageddon_segs):
        ax.plot(seg.real, seg.imag, color="#1d3557", alpha=0.6, lw=1.3,
                label="Armageddon (сжатие)" if i == 0 else "")

    inv_arr, sync_arr = np.array(inv_nodes), np.array(sync_nodes)
    ax.scatter(inv_arr.real, inv_arr.imag, color="#f4a261", edgecolor="black", zorder=5, s=38, label="Узел !i (t = T/2)")
    ax.scatter(sync_arr.real, sync_arr.imag, color="#2a9d8f", edgecolor="black", zorder=6, s=38, label="Синтез (t mod T = 0)")

    ax.axhline(0, color="gray", lw=0.7, ls="--")
    ax.axvline(0, color="gray", lw=0.7, ls="--")
    ax.set_aspect("equal")
    ax.set_title(f"Фазовый портрет аттрактора «Babylon !i Armageddon» (T={T}, R_max={r_max})")
    ax.set_xlabel("Re(z)")
    ax.set_ylabel("Im(z)")
    ax.legend(loc="upper right", fontsize=9)
    ax.grid(True, alpha=0.3)
    plt.tight_layout()
    plt.savefig(os.path.join(out_dir, "phase_portrait.png"), dpi=200)
    plt.close(fig)

    # 2. Временная осциллограмма |z(t)| и инварианта |I_k|
    fig, ax = plt.subplots(figsize=(11, 4.2))
    ticks = np.arange(len(z_mags))
    ax.plot(ticks, z_mags, color="#2a9d8f", lw=1.6, label="Модуль состояния |z(t)|")
    ax.step(ticks, inv_mags, where="post", color="#e63946", ls="--", lw=1.5, label="Инвариант синтеза |I_k|")
    for c in range(cycles):
        ax.axvspan(c * T, c * T + half_T, color="#f4a261", alpha=0.08)
    ax.set_title(f"Временная развертка амплитуды |z(t)| и инварианта |I_k| (T={T}, заливка — фаза Babylon)")
    ax.set_xlabel("Такт времени (t)")
    ax.set_ylabel("Модуль вектора")
    ax.set_xlim(0, T * cycles)
    ax.legend(loc="upper right", fontsize=9)
    ax.grid(True, alpha=0.25)
    plt.tight_layout()
    plt.savefig(os.path.join(out_dir, "time_waveform.png"), dpi=200)
    plt.close(fig)

if __name__ == "__main__":
    generate_phase_and_waveform()

from matplotlib.animation import FuncAnimation, PillowWriter

def generate_cycle_gif(out_dir="docs/images"):
    os.makedirs(out_dir, exist_ok=True)
    T, r, theta_deg, eps, delta, r_max, cycles = 24, 1.18, 15.0, 0.04, 0.95, 5.0, 12
    half_T = T // 2
    alpha = r * np.exp(1j * np.radians(theta_deg))
    state, invariant = complex(1.0, 0.0), complex(0.0, 0.0)

    pts = [state]
    phases = ["BABYLON"]
    inv_nodes, sync_nodes = [], [state]

    for tick in range(1, T * cycles + 1):
        pos = tick % T
        if pos == 0:
            invariant = limit_amp(delta * invariant + eps * state, r_max * 0.5)
            state = -1j * state.conjugate() + invariant
            sync_nodes.append(state)
            ph = "SYNTHESIS"
        elif pos == half_T:
            state = -1j * state.conjugate()
            inv_nodes.append(state)
            ph = "INVERSION_!i"
        elif pos < half_T:
            state = limit_amp(state * alpha + invariant * 0.1, r_max)
            ph = "BABYLON"
        else:
            state = (state - invariant * 0.1) / alpha
            ph = "ARMAGEDDON"
        pts.append(state)
        phases.append(ph)

    pts = np.array(pts)
    fig, ax = plt.subplots(figsize=(6.5, 6.5))
    ax.set_xlim(-3.3, 3.3)
    ax.set_ylim(-3.3, 3.3)
    ax.set_aspect("equal")
    ax.axhline(0, color="gray", lw=0.6, ls="--")
    ax.axvline(0, color="gray", lw=0.6, ls="--")
    ax.grid(True, alpha=0.25)

    trail_line, = ax.plot([], [], color="#1d3557", alpha=0.45, lw=1.2, label="Траектория")
    active_line, = ax.plot([], [], color="#e63946", lw=2.2, label="Текущий виток")
    head_dot, = ax.plot([], [], "o", color="#f4a261", markersize=8, markeredgecolor="black", zorder=6)
    inv_scat = ax.scatter([], [], color="#f4a261", edgecolor="black", s=35, zorder=5, label="Узел !i")
    sync_scat = ax.scatter([], [], color="#2a9d8f", edgecolor="black", s=35, zorder=5, label="Синтез (t mod T = 0)")
    status_text = ax.text(0.03, 0.95, "", transform=ax.transAxes, fontsize=10, fontweight="bold")
    ax.legend(loc="lower right", fontsize=8.5)
    ax.set_title("Эволюция лепестков цикла «Babylon !i Armageddon» (T=24)")

    step_stride = 2  # рендерим каждый 2-й такт (144 кадра) для компактного размера GIF
    frames = list(range(1, len(pts), step_stride))

    def update(frame_idx):
        trail_line.set_data(pts[:frame_idx+1].real, pts[:frame_idx+1].imag)
        start_c = (frame_idx // T) * T
        active_line.set_data(pts[start_c:frame_idx+1].real, pts[start_c:frame_idx+1].imag)
        head_dot.set_data([pts[frame_idx].real], [pts[frame_idx].imag])

        n_inv = (frame_idx + half_T) // T
        if n_inv > 0 and len(inv_nodes) >= n_inv:
            arr_i = np.array(inv_nodes[:n_inv])
            inv_scat.set_offsets(np.c_[arr_i.real, arr_i.imag])

        n_sync = (frame_idx // T) + 1
        arr_s = np.array(sync_nodes[:n_sync])
        sync_scat.set_offsets(np.c_[arr_s.real, arr_s.imag])

        status_text.set_text(f"Цикл: {frame_idx // T + 1}/{cycles} | Такт: {frame_idx} | {phases[frame_idx]}")
        return trail_line, active_line, head_dot, inv_scat, sync_scat, status_text

    anim = FuncAnimation(fig, update, frames=frames, interval=55, blit=True)
    anim.save(os.path.join(out_dir, "cycle_evolution.gif"), writer=PillowWriter(fps=18))
    plt.close(fig)

if __name__ == "__main__":
    generate_phase_and_waveform()
    generate_cycle_gif()
