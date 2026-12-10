// readtest.c: the loader's reader of heaps (runtime/heaps.c, the file itself) run on this PC over memory the game's own heap code
// made in the emulator (seadheaps.py, closedloop.py), with the game's image in place so that names and tables resolve.
//   readtest <main image> <misc.bin> <table .byml> <mods folder> <MB mapped when first refused, 0: never> <arena.bin> [more arenas, as later looks]
// Each arena is looked at twice and its free blocks' pages checked, as the loader's thread does; then heaps.txt is written to
// $NX2_FOLDER, and, if a refusal is given, the table for the next start (fit.c: fit-next.zs, fit-next.txt).
//   gcc -O1 -g -Wall -DNX2_LOADER -Istubs -I. -I<loader>/runtime -DHEAPS_C='"<loader>/runtime/heaps.c"' -o readtest readtest.c <loader>/runtime/fit.c
#include <fcntl.h>
#include <sys/mman.h>
#include <sys/stat.h>
#include <unistd.h>

#include <switch.h>

#include "nx2.h"
#include "pc.h"
#include HEAPS_C
static const u64 ARENA = 0x100000000ull, MISC = 0x410000000ull, IMAGE_FROM = 0x10000;
static u64 image_end, arena_size;
int nx2_where(u64 host, const char **module, u64 *offset) {
    if (host >= IMAGE_FROM && host < image_end) {
        *module = "main", *offset = host;
        return 1;
    }
    return 0;
}
void nx2_heap_game(u64 *base, u64 *size) { *base = ARENA, *size = arena_size; }
u32 svcQueryMemory(MemoryInfo *mi, u32 *pi, u64 at) {
    (void)pi;
    if (at >= ARENA && at < ARENA + arena_size) *mi = (MemoryInfo){ARENA, arena_size, MemType_Heap, 0, 3, 0, 0, 0};
    else if (at >= MISC && at < MISC + (1 << 20)) *mi = (MemoryInfo){MISC, 1 << 20, 3, 0, 1, 0, 0, 0};
    else if (at >= IMAGE_FROM && at < image_end) *mi = (MemoryInfo){IMAGE_FROM, image_end - IMAGE_FROM, 3, 0, 1, 0, 0, 0};
    else *mi = (MemoryInfo){at & ~0xFFFull, 0x1000, 0, 0, 0, 0, 0, 0};  // (nothing there)
    return 0;
}
static void put(const char *path, u64 at, u64 skip, u64 *size) {
    const int fd = open(path, O_RDONLY);
    struct stat st;
    if (fd < 0 || fstat(fd, &st)) exit((perror(path), 1));
    const u64 n = (st.st_size - skip + 0xFFF) & ~0xFFFull;
    if (mmap((void *)at, n, PROT_READ, MAP_PRIVATE | MAP_FIXED, fd, skip) != (void *)at) exit((perror("mmap"), 1));
    close(fd);
    if (size) *size = n;
}
int main(int argc, char **argv) {
    if (argc < 7) return 1;
    u64 n = 0;
    put(argv[1], IMAGE_FROM, IMAGE_FROM, &n);
    image_end = IMAGE_FROM + n;
    put(argv[2], MISC, 0, NULL);
    nx2_fit_start(argv[4], 0);
    {
        static u8 table[1 << 16];
        FILE *f = fopen(argv[3], "rb");
        if (!f) return (perror(argv[3]), 1);
        const u64 size = fread(table, 1, sizeof table, f);
        fclose(f);
        nx2_fit_table_is(table, size, table, size, 1, "Product.Nin_Ounce_NVN2.HeapDef.byml.zs");
    }
    const u64 mapped = strtoull(argv[5], NULL, 10) << 20;
    for (int k = 6; k < argc; k++) {
        put(argv[k], ARENA, 0, &arena_size);
        lo = ARENA, hi = ARENA + arena_size;
        if (k == 6) {
            const u64 by_page = root_find(ARENA, arena_size, 0x1000);
            printf("the first heap: %llx looked for at each page\n", (unsigned long long)by_page);
            root_at = by_page;
            if (!root_at) return 2;
        }
        for (u32 j = 0; j < 4; j++) look(), nx2_fit_looked(looks_done);
        fresh_pass();
    }
    if (mapped) nx2_heaps_short(mapped);
    nx2_heaps_said("read on the PC");
    file_write();
    fit_made(1);
    return 0;
}
