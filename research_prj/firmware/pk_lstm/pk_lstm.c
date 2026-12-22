#include <math.h>
#include "pk_lstm.h"

static float sigm(float z) { return 1.0f / (1.0f + expf(-z)); }

void pk_lstm_forward(const float *x, float *out) {
    float h[PK_U] = {0}, c[PK_U] = {0}, z[4 * PK_U];
    for (int t = 0; t < PK_T; ++t) {
        const float *xt = x + t * PK_F;
        for (int j = 0; j < 4 * PK_U; ++j) {           /* z = x W + h U + b  (Keras gate order i,f,g,o) */
            float acc = PK_B[j];
            for (int k = 0; k < PK_F; ++k) acc += xt[k] * PK_W[k * 4 * PK_U + j];
            for (int k = 0; k < PK_U; ++k) acc += h[k] * PK_U_REC[k * 4 * PK_U + j];
            z[j] = acc;
        }
        for (int u = 0; u < PK_U; ++u) {
            float i = sigm(z[u]), f = sigm(z[PK_U + u]), g = tanhf(z[2 * PK_U + u]), o = sigm(z[3 * PK_U + u]);
            c[u] = f * c[u] + i * g;
            h[u] = o * tanhf(c[u]);
        }
        float s = PK_BD[0];
        for (int u = 0; u < PK_U; ++u) s += h[u] * PK_WD[u];
        out[t] = sigm(s);
    }
}
