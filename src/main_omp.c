#define _POSIX_C_SOURCE 200112L
#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <math.h>
#include <time.h>
#include <omp.h>

#ifndef M_PI
#define M_PI 3.14159265358979323846
#endif

#define LANES 16
#define PERIOD 256
#define Q16_ONE 65536.0

#define THETA_STEPS 1024
#define EPS_STEPS   16
#define TOTAL_POINTS (THETA_STEPS * EPS_STEPS)

extern void cycle_run_avx512_omp(
    uint64_t num_ticks,
    uint64_t warmup_ticks,
    int32_t *state_re,
    int32_t *state_im,
    int32_t *inv_re,
    int32_t *inv_im,
    const int32_t *a_re,
    const int32_t *a_im,
    const int32_t *ia_re,
    const int32_t *ia_im,
    const uint32_t *eps_shift,
    int32_t *hist_re,
    int32_t *hist_im
);

static void* alloc64(size_t bytes) {
    void *ptr = NULL;
    if (posix_memalign(&ptr, 64, bytes) != 0) {
        perror("posix_memalign");
        exit(EXIT_FAILURE);
    }
    return ptr;
}

static double get_time_sec(void) {
    struct timespec ts;
    clock_gettime(CLOCK_MONOTONIC, &ts);
    return ts.tv_sec + ts.tv_nsec * 1e-9;
}

static int classify_plateau(double f_prec) {
    const double tol = 0.0025;
    if (fabs(f_prec - 0.0)        < tol) return 1;
    if (fabs(f_prec - 0.25)       < tol) return 2;
    if (fabs(f_prec - (1.0/3.0))  < tol) return 3;
    if (fabs(f_prec - 0.5)        < tol) return 4;
    return 0;
}

int main(void) {
    const uint64_t warmup_cycles = 1000;
    const uint64_t record_cycles = 500;
    const uint64_t warmup_ticks  = warmup_cycles * PERIOD;
    const uint64_t total_ticks   = (warmup_cycles + record_cycles) * PERIOD;

    const int num_batches = TOTAL_POINTS / LANES;
    const double r_growth = 1.0128;
    const double theta_min = 0.00;
    const double theta_max = 10.00;

    double   *out_theta   = malloc(TOTAL_POINTS * sizeof(double));
    uint32_t *out_shift   = malloc(TOTAL_POINTS * sizeof(uint32_t));
    double   *out_fprec   = malloc(TOTAL_POINTS * sizeof(double));
    double   *out_radius  = malloc(TOTAL_POINTS * sizeof(double));
    int      *out_plateau = malloc(TOTAL_POINTS * sizeof(int));

    double t0 = get_time_sec();

    #pragma omp parallel
    {
        int32_t  *state_re  = alloc64(LANES * sizeof(int32_t));
        int32_t  *state_im  = alloc64(LANES * sizeof(int32_t));
        int32_t  *inv_re    = alloc64(LANES * sizeof(int32_t));
        int32_t  *inv_im    = alloc64(LANES * sizeof(int32_t));
        int32_t  *a_re      = alloc64(LANES * sizeof(int32_t));
        int32_t  *a_im      = alloc64(LANES * sizeof(int32_t));
        int32_t  *ia_re     = alloc64(LANES * sizeof(int32_t));
        int32_t  *ia_im     = alloc64(LANES * sizeof(int32_t));
        uint32_t *eps_shift = alloc64(LANES * sizeof(uint32_t));
        int32_t  *hist_re   = alloc64(record_cycles * LANES * sizeof(int32_t));
        int32_t  *hist_im   = alloc64(record_cycles * LANES * sizeof(int32_t));

        #pragma omp for schedule(static)
        for (int b = 0; b < num_batches; b++) {
            for (int k = 0; k < LANES; k++) {
                int global_idx = b * LANES + k;
                int eps_idx    = global_idx / THETA_STEPS;
                int theta_idx  = global_idx % THETA_STEPS;

                double theta_deg = theta_min + (theta_max - theta_min) * theta_idx / (THETA_STEPS - 1);
                uint32_t s_val   = (uint32_t)(eps_idx + 1);

                out_theta[global_idx] = theta_deg;
                out_shift[global_idx] = s_val;

                state_re[k]  = (int32_t)(1.0 * Q16_ONE);
                state_im[k]  = 0;
                inv_re[k]    = 0;
                inv_im[k]    = 0;
                eps_shift[k] = s_val;

                double rad = theta_deg * M_PI / 180.0;
                a_re[k]  = (int32_t)llround(r_growth * cos(rad) * Q16_ONE);
                a_im[k]  = (int32_t)llround(r_growth * sin(rad) * Q16_ONE);
                ia_re[k] = (int32_t)llround((1.0 / r_growth) * cos(-rad) * Q16_ONE);
                ia_im[k] = (int32_t)llround((1.0 / r_growth) * sin(-rad) * Q16_ONE);
            }

            cycle_run_avx512_omp(
                total_ticks, warmup_ticks,
                state_re, state_im, inv_re, inv_im,
                a_re, a_im, ia_re, ia_im, eps_shift,
                hist_re, hist_im
            );

size_t valid_snaps = record_cycles - 1;
for (int k = 0; k < LANES; k++) {
int global_idx = b * LANES + k;
double total_dphi = 0.0;
double prev_phi = atan2((double)hist_im[k], (double)hist_re[k]);
for (size_t s = 1; s < valid_snaps; s++) {
double re = (double)hist_re[s * LANES + k];
double im = (double)hist_im[s * LANES + k];
double phi = atan2(im, re);
double dphi = phi - prev_phi;
while (dphi >  M_PI) dphi -= 2.0 * M_PI;
while (dphi < -M_PI) dphi += 2.0 * M_PI;
total_dphi += fabs(dphi);
prev_phi = phi;
}
double f_prec = (total_dphi / (valid_snaps - 1)) / (2.0 * M_PI);
out_fprec[global_idx]   = f_prec;
out_plateau[global_idx] = classify_plateau(f_prec);
out_radius[global_idx]  = hypot((double)state_re[k] / Q16_ONE,
(double)state_im[k] / Q16_ONE);
}
}
free(state_re); free(state_im); free(inv_re); free(inv_im);
free(a_re); free(a_im); free(ia_re); free(ia_im);
free(eps_shift); free(hist_re); free(hist_im);
}
double t1 = get_time_sec();
FILE *fp = fopen("arnold_map.csv", "w");
fprintf(fp, "theta_deg,eps_shift,eps_val,f_prec_norm,final_radius,plateau_id\n");
for (int i = 0; i < TOTAL_POINTS; i++) {
fprintf(fp, "%.6f,%u,%.8f,%.6f,%.6f,%d\n",
out_theta[i], out_shift[i], 1.0 / (1u << out_shift[i]),
out_fprec[i], out_radius[i], out_plateau[i]);
}
fclose(fp);
printf("Done: %d points in %.2f ms\n", TOTAL_POINTS, (t1 - t0) * 1000.0);
free(out_theta); free(out_shift); free(out_fprec); free(out_radius); free(out_plateau);
return 0;
}
