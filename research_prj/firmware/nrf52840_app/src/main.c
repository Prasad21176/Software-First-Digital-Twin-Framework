/* UNTESTED on hardware. Zephyr (nRF Connect SDK) app: runs the PK LSTM once and prints cycle count.
 * Build:  west build -b nrf52840dk/nrf52840 firmware/nrf52840_app      Flash: west flash
 * Replace the dummy input with features built from the real/literature sensor traces
 * (same encoding as bisc/pk.py::encode). Compare the printed output with Keras to validate. */
#include <zephyr/kernel.h>
#include <zephyr/sys/printk.h>
#include "pk_lstm.h"

static float x[PK_T * PK_F];
static float y[PK_T];

int main(void)
{
    for (int t = 0; t < PK_T; ++t) {            /* dummy example: t_norm ramp, mid-range covariates, drug 0 */
        float *r = &x[t * PK_F];
        r[0] = (float)t / (PK_T - 1); r[1] = 0.4f; r[2] = 0.3f; r[3] = 0.0f; r[4] = 0.16f; r[5] = 1.0f;
    }
    uint32_t t0 = k_cycle_get_32();
    pk_lstm_forward(x, y);
    uint32_t cycles = k_cycle_get_32() - t0;
    uint32_t us = (uint32_t)k_cyc_to_us_floor64(cycles);
    printk("PK LSTM: %u cycles (%u us). y[0]=%d/1000 y[12]=%d/1000 y[48]=%d/1000\n", cycles, us,
           (int)(y[0] * 1000), (int)(y[12] * 1000), (int)(y[PK_T - 1] * 1000));
    return 0;
}
