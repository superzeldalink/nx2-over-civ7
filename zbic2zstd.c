// zbic2zstd <in> <out>: a ZBIC frame written again as the Zstandard frame it stands for (the loader's own zbic.c, built for the host)
#define NX2_LOADER
#include <stdio.h>
#include <stdlib.h>
#include "zbic.c"
int main(int argc, char **argv) {
    if (argc != 3) return 2;
    FILE *f = fopen(argv[1], "rb");
    if (!f) return 1;
    fseek(f, 0, SEEK_END);
    long n = ftell(f);
    fseek(f, 0, SEEK_SET);
    u8 *in = malloc(n), *out = malloc(n + (n >> 3) + (1 << 20));
    if (fread(in, 1, n, f) != (size_t)n) return 1;
    s64 len = nx2_zbic_to_zstd(in, n, out, n + (n >> 3) + (1 << 20));
    if (len < 0) { fprintf(stderr, "not a ZBIC frame, or damaged (%lld)\n", (long long)len); return 1; }
    f = fopen(argv[2], "wb");
    fwrite(out, 1, len, f);
    fclose(f);
    return 0;
}
