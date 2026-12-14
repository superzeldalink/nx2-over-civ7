// rowtest.c: two pieces of the loader's heap measuring that the emulator's rounds don't reach, on the PC.
//   1. the reader's table of heaps when it is full (heaps.c, entry): a heap that ended makes room, a large one is not lost;
//   2. the notes of what is taken from heaps (allocs.c): kinds, counts, the file.
//   gcc -O1 -g -Wall -DNX2_LOADER -Istubs -I. -I<loader>/runtime -DHEAPS_C='"<loader>/runtime/heaps.c"' -DALLOCS_C='"<loader>/runtime/allocs.c"' -o rowtest rowtest.c <loader>/runtime/fit.c
#include <switch.h>

#include "nx2.h"
#include "pc.h"
#include HEAPS_C
#include ALLOCS_C
static char names[4][16] = {"Small", "Large", "Late", "Pool"};
int nx2_where(u64 host, const char **module, u64 *offset) {
    *module = "main", *offset = host;
    return host >= 0x1000;
}
void nx2_heap_game(u64 *base, u64 *size) { *base = 0, *size = 0; }
u32 svcQueryMemory(MemoryInfo *mi, u32 *pi, u64 at) {
    (void)pi;
    *mi = (MemoryInfo){at & ~0xFFFull, 0x1000, MemType_Heap, 0, 3, 0, 0, 0};
    if (at >= (u64)names && at < (u64)names + sizeof names) mi->addr = (u64)names, mi->size = sizeof names;
    return 0;
}
static int bad;
#define CHECK(what, ok) do { const int good_ = (ok); printf("  %-78s %s\n", what, good_ ? "ok" : "WRONG"); bad += !good_; } while (0)
static u64 zeros_half(u64 from, u64 to) { return (to - from) / 2; }
int main(void) {
    printf("the reader's table, full (%u rows):\n", (u32)HEAPS);
    // every row taken: the first 100 small heaps that ended long ago, the rest in the tree now
    looks_done = 50;
    for (u32 k = 0; k < HEAPS; k++) {
        Heap *h = entry(0x100000 + k * 0x1000ull, 0x100000 + k * 0x1000ull, k < 100 ? 1024 + k : (8u << 20) + k, 0x1000, 0x5000, (u64)names[k < 100 ? 0 : 1], 3);
        if (!h) return 2;
        h->last = k < 100 ? 10 : 50, h->looks = 7;
    }
    CHECK("all rows in use", nheaps == HEAPS);
    Heap *late = entry(0x90000000, 0x90000000, 1800u << 20, 0x1000, 0x5000, (u64)names[2], 3);
    CHECK("a large heap made late gets a row", late != NULL);
    CHECK("... the smallest ended heap's", late == &heaps[0]);
    CHECK("... with nothing left of the heap before", late && late->looks == 0 && late->size == (1800u << 20) && !strcmp(late->name, "Late"));
    CHECK("... and no more rows than there are", nheaps == HEAPS && rows_reused == 1);
    CHECK("the same heap again is the same row", entry(0x90000000, 0x90000000, 1800u << 20, 0x1000, 0x5000, (u64)names[2], 3) == late);
    if (late) late->last = 51;
    for (u32 k = 1; k < 100; k++) {
        Heap *h = entry(0xA0000000 + k * 0x1000ull, 0xA0000000 + k * 0x1000ull, 512, 0x1000, 0x5000, (u64)names[0], 5);
        if (!h) return 3;
        h->last = 51;  // (in the tree now)
    }
    CHECK("99 more small heaps take the other ended ones' rows", rows_reused == 100);
    CHECK("a small heap when none has ended: no row, nothing lost", entry(0xB0000000, 0xB0000000, 512, 0x1000, 0x5000, (u64)names[0], 5) == NULL && rows_reused == 100);
    looks_done = 60;  // (ten looks on: the large heaps of before have not been in the tree since look 50)
    Heap *small = entry(0xB0000000, 0xB0000000, 512, 0x1000, 0x5000, (u64)names[0], 5);
    CHECK("a small heap takes a small ended heap's row, not a large one's", small && small->size == 512 && rows_reused == 101);
    u32 large = 0;
    for (u32 k = 0; k < nheaps; k++) large += heaps[k].size >= (8u << 20);
    CHECK("the large heaps are all still there", large == HEAPS - 100 + 1);

    printf("what is taken from heaps:\n");
    struct { u64 vt, pad[3]; const char *name; } heap_a = {0, {0}, names[3]}, heap_b = {0, {0}, names[1]};
    nx2_allocs_noted((u64)&heap_a, 250u << 20, 8, 0x40000000, 250u << 20, 0x123456, 0);
    nx2_allocs_noted((u64)&heap_a, 250u << 20, 8, 0x50000000, 300u << 20, 0x123456, 0);
    nx2_allocs_noted((u64)&heap_a, 250u << 20, 8, 0, 1u << 20, 0x123456, 0);
    nx2_allocs_noted((u64)&heap_b, 2u << 20, -4096, 0x60000000, 64u << 20, 0x654321, 0);
    nx2_allocs_noted((u64)&heap_b, 4096, 8, 0, 100, 0x777777, 0);
    CHECK("three kinds of four pieces and two that couldn't be given", nkinds == 3 && kinds[0].count == 2 && kinds[0].failed == 1 && kinds[2].failed == 1 && fails == 2);
    CHECK("the first kind: its heap's name, its last piece, the largest piece before the first", !strcmp(kinds[0].name, "Pool") && kinds[0].last == 0x50000000 && kinds[0].most == (250u << 20));
    nx2_allocs_checked(zeros_half);
    CHECK("the zeros of the large ones are asked for (not of one under 4 MB)", kinds[0].zeros == (125u << 20) && kinds[1].zeros == ~0ull);
    real = (Take)1;  // (as if watched: the file is written only then)
    nx2_allocs_written();
    FILE *f = fopen(nx2_file("allocs.txt"), "rb");
    static char text[4096];
    const size_t n = f ? fread(text, 1, sizeof text - 1, f) : 0;
    if (f) fclose(f);
    text[n] = 0;
    fputs(text, stdout);
    CHECK("the file: the largest first, with its heap and who asked", strstr(text, "\n262144000\t2\t1\t8\t262144000\t131072000\t50000000\t") && strstr(text, "\tPool\tmain+123456\n") && strstr(text, "\n2097152\t1\t0\t-4096\t"));
    Nx2FitMiss miss;
    CHECK("a class that succeeded as well as failing is not a shortage", !nx2_allocs_miss(&miss));
    nkinds = 0;
    nx2_allocs_noted((u64)&heap_a, 450u << 20, 4096, 0, 415u << 20, 0x123456, 0);
    CHECK("an unfilled request retains the heap identity and contiguous room",
          nx2_allocs_miss(&miss) && miss.size == (450u << 20) && miss.most == (415u << 20) &&
          miss.heap == (u64)&heap_a && !strcmp(miss.name, "Pool") && miss.failed == 1);
    nx2_allocs_noted((u64)&heap_a, 450u << 20, 4096, 0x40000000, 455u << 20, 0x123456, 0);
    CHECK("a successful retry clears the shortage", !nx2_allocs_miss(&miss));
    printf(bad ? "%d WRONG\n" : "ALL AS EXPECTED\n", bad);
    return bad != 0;
}
