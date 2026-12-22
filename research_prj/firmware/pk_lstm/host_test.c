/* Host-side check: reads PK_T*PK_F floats (binary, little-endian) from argv[1], writes PK_T floats to stdout (binary). */
#include <stdio.h>
#include "pk_lstm.h"
#ifdef _WIN32
#include <fcntl.h>
#include <io.h>
#endif

int main(int argc, char **argv) {
#ifdef _WIN32
    _setmode(_fileno(stdout), _O_BINARY);
#endif
    if (argc < 2) return 1;
    FILE *f = fopen(argv[1], "rb");
    if (!f) return 1;
    static float x[PK_T * PK_F], y[PK_T];
    if (fread(x, sizeof(float), PK_T * PK_F, f) != (size_t)(PK_T * PK_F)) {
        fclose(f);
        return 2;
    }
    fclose(f);
    pk_lstm_forward(x, y);
    fwrite(y, sizeof(float), PK_T, stdout);
    return 0;
}
