# Babylon !i Armageddon — AVX-512 & OpenMP Arnold Tongue Scanner

High-performance computing suite (**NASM x86-64 AVX-512 + C / OpenMP + Python**) for researching the nonlinear cyclic model **"Babylon !i Armageddon"**, stroboscopic frequency locking (**Arnold tongues**), and rational Farey plateaus in Q16.16 fixed-point arithmetic.

## 1. Mathematical Model

The system evolves in discrete time $n \ge 0$ with a fixed synchronization period $T = 256$. The phase inversion operator **!i** ($\hat{O}_{!i}(z) = -i\bar{z}$) splits each cycle into two opposing half-waves:

* **Expansion (*Babylon*):** Radial growth and angular rotation by $\alpha = r e^{i\theta}$ for $0 < n \bmod T < T/2$, bounded by a phase-preserving limiter $\mathcal{L}_R(z)$.
* **Phase Flip (!i):** Orthogonal reflection ($\text{Re} \leftrightarrow -\text{Im}$) at $n \bmod T = T/2$.
* **Reduction (*Armageddon*):** Inverse step $\alpha^{-1}$ for $T/2 < n \bmod T < T$.
* **Cycle Synthesis:** Update of the invariant vector $\vec{I}_{k+1}$ using transfer rate $\varepsilon = 2^{-s}$ at $n \bmod T = 0$.

## 2. Hardware Architecture (Q16.16 & AVX-512)

The core routine uses 32-bit signed fixed-point math (**Q16.16**, where $1.0 \equiv 65536$) across 16 parallel channels:

* **SoA Layout:** 64-byte aligned arrays for real and imaginary components.
* **Saturating Multiplication:** 64-bit widening multiply followed by arithmetic shift and signed saturation.
* **Fast Limiter Division:** Reciprocal approximation (`vrcp14ps`) refined with one Newton–Raphson step.
* **Per-Lane Shift:** Variable arithmetic shifts (`vpsravd`) for 2D parameter sweeps over $\varepsilon_k = 2^{-s_k}$.
* **Non-Temporal Streaming:** Cache-bypassing snapshot writes after warmup.

## 3. Build & Run

Requires an x86-64 CPU with **AVX-512F** and **AVX-512DQ**, **GCC** (with OpenMP), **NASM**, and **Python 3.10+** (`pandas`, `numpy`, `matplotlib`).

```bash
make && make run
```

This compiles the scanner, sweeps 16,384 trajectories into `arnold_map.csv`, and generates the Arnold tongue heatmap and Farey staircase plots.

## 4. Documentation

See `docs/CHRONICLE.md` for the full English research and engineering chronicle.
