// ipstest.c: the loader's own reader of .ips files (runtime/ips.h, the file itself) given a card folder's exefs_patches and a
// program's memory image, on the PC: does the loader take the patch, and what does the image look like after?
//   ipstest <exefs_patches folder> <build id, 64 hex digits (zeros after the 20 bytes)> <main image> <text size hex> <out image>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#include "ips.h"
static void said(const char *rel, Nx2IpsStatus status, const Nx2IpsResult *r, void *user) {
    (void)user;
    printf("%s: %s", rel, nx2_ips_status_str(status));
    if (r) printf(" (%u hunks, %llu bytes)", r->hunks, (unsigned long long)r->bytes);
    printf("\n");
}
int main(int argc, char **argv) {
    if (argc < 6) return 1;
    uint8_t id[32] = {0};
    for (int k = 0; k < 32 && argv[2][2 * k] && argv[2][2 * k + 1]; k++) {
        char b[3] = {argv[2][2 * k], argv[2][2 * k + 1], 0};
        id[k] = (uint8_t)strtoul(b, NULL, 16);
    }
    FILE *f = fopen(argv[3], "rb");
    if (!f) return 2;
    fseek(f, 0, SEEK_END);
    const long n = ftell(f);
    fseek(f, 0, SEEK_SET);
    uint8_t *img = malloc(n);
    if (fread(img, 1, n, f) != (size_t)n) return 3;
    fclose(f);
    const uint64_t text = strtoull(argv[4], NULL, 16);
    const Nx2IpsSegment segs[1] = {{0, text}};
    const unsigned applied = nx2_ips_apply_dir(argv[1], id, img, (uint64_t)n, segs, 1, said, NULL);
    printf("%u patch file(s) applied\n", applied);
    f = fopen(argv[5], "wb");
    fwrite(img, 1, n, f);
    fclose(f);
    return 0;
}
