#ifndef PK_LSTM_H
#define PK_LSTM_H
#include "pk_lstm_weights.h"

/* x: PK_T rows of PK_F floats (row-major)  ->  out: PK_T peak-normalised concentrations (0..1).
 * No heap, no tensor arena: RAM use is ~ (2*PK_U + 4*PK_U) floats of local state. */
void pk_lstm_forward(const float *x, float *out);

#endif
