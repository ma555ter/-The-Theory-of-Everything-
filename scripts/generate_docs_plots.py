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
