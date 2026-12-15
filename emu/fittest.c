// fittest.c: the loader's fit.c (the file itself) run on the PC.
//   fittest table <table .byml> <heaps.txt> <MB to take | all | needed> <out .byml>     the rule alone: the table that fits, and "told N there N taken N"
//   fittest start <mods folder>                                                         what a start does ($NX2_FOLDER: the game's folder)
//   fittest patch <seconds> [died] [short]                                             a start with changes to the code that may be on trial, the game running so long
//   fittest own <main image> <hex size of its code> <build id>                         the changes to a game's code made by rule (fit.c's nx2_own_patches)
//   fittest tableis <table, unpacked> <name>                                           a run with the game's own table: kept for the rule of the first table
//   fittest trial <mods folder> <seconds> [died] [blind]                               a start (the first table by rule, if its figures are there), then so long a run
//   fittest run <mods folder> <heaps.txt> [died] [upto N]                               a start, then a run measured as heaps.txt says: each look told,
//                                                                                       the table for the next start made if it ran short, the end if it died
//   fittest balance <mods folder> <heaps.txt> <name> <bytes> <largest> <failed> [cancel]   replay an unresolved allocation at two observations
// (gcc -O1 -g -Wall -Istubs -o fittest fittest.c <loader>/runtime/fit.c)
#include <switch.h>

#include "nx2.h"
#include "pc.h"
int nx2_where(u64 host, const char **module, u64 *offset) { (void)host, (void)module, (void)offset; return 0; }
void nx2_heaps_said(const char *when) { (void)when; }

enum { MOST = 7936 };
static Nx2FitHeap m[MOST];
static char names[MOST][64];
static u32 n, looks, torn, seconds, told, apart;
static u64 mapped;
static void measured(const char *path) {
    FILE *f = fopen(path, "rb");
    if (!f) exit((perror(path), 1));
    static char line[4096];
    while (fgets(line, sizeof line, f)) {
        line[strcspn(line, "\n")] = 0;
        if (!line[0] || line[0] == '#') continue;
        char *col[24];
        u32 c = 0;
        for (char *p = line; p && c < 24; p = strchr(p, '\t'), p = p ? (*p = 0, p + 1) : NULL) col[c++] = p;
        if (c < 20) {
            unsigned long long a = 0;
            unsigned b = 0, d = 0, e = 0;
            if (sscanf(line, "looks %u torn %u seconds %u", &b, &d, &e) == 3) looks = b, torn = d, seconds = e;
            else if (sscanf(line, "game %llx told %u", &a, &b) == 2) told = b, nx2_game_title_id = a;
            else if (sscanf(line, "short %llu", &a) == 1) mapped = a;
            else if (sscanf(line, "apart %u", &b) == 1) apart = b;
            continue;
        }
        if (n >= MOST) exit(3);
        snprintf(names[n], sizeof names[n], "%s", col[19]);
        m[n] = (Nx2FitHeap){strtoull(col[0], NULL, 16), strtoull(col[2], NULL, 16), strtoull(col[4], NULL, 10), strtoull(col[12], NULL, 10), strtoull(col[17], NULL, 10),
                            !strcmp(col[6], "exp"), (u32)atoi(col[7]), (u32)atoi(col[15]), (u32)atoi(col[8]), (u32)atoi(col[14]), names[n]};
        n++;
    }
    fclose(f);
}
static u8 *whole(const char *path, u64 *size) {
    FILE *f = fopen(path, "rb");
    if (!f) return NULL;
    static u8 b[4][1 << 20];
    static int k;
    u8 *to = b[k++ & 3];
    *size = fread(to, 1, 1 << 20, f);
    fclose(f);
    return to;
}
// (a .zs of raw blocks, as fit.c and heapdef.py write them, unpacked; a .byml as it is)
static u8 *unpacked(u8 *d, u64 *size) {
    if (*size < 6 || d[0] != 0x28 || d[1] != 0xB5 || d[2] != 0x2F || d[3] != 0xFD) return d;
    static u8 out[1 << 20];
    u64 at = d[4] == 0x20 ? 6 : d[4] == 0x60 ? 7 : 9, to = 0;
    for (;;) {
        const u32 head = d[at] | d[at + 1] << 8 | d[at + 2] << 16, len = head >> 3;
        if (head & 6) exit((fprintf(stderr, "a packed block: not a table written here\n"), 4));
        memcpy(out + to, d + at + 3, len);
        to += len, at += 3 + len;
        if (head & 1) break;
    }
    *size = to;
    return out;
}
int main(int argc, char **argv) {
    if (getenv("NX2_TEST_TITLE")) nx2_game_title_id = strtoull(getenv("NX2_TEST_TITLE"), NULL, 16);
    if (getenv("NX2_TEST_VERSION")) snprintf(nx2_game_display_version, sizeof nx2_game_display_version, "%s", getenv("NX2_TEST_VERSION"));
    if (getenv("NX2_TEST_MEMORY")) nx2_game_cfg_mb = (u32)atoi(getenv("NX2_TEST_MEMORY"));
    if (argc >= 6 && !strcmp(argv[1], "table")) {
        u64 size = 0;
        u8 *t = whole(argv[2], &size);
        if (!t) return 1;
        t = unpacked(t, &size);
        measured(argv[3]);
        const s64 short_of = (s64)apart - (s64)(mapped >> 20);
        const s64 take = !strcmp(argv[4], "all") ? -1 : !strcmp(argv[4], "needed") ? (mapped && apart ? (short_of > 0 ? short_of : 0) + 64 : -1) : atoll(argv[4]);
        static u8 out[1 << 20];
        static char said[8000];
        u32 told_new = 0, there = 0, taken = 0;
        if (!nx2_fit_table(t, size, out, m, n, torn, looks, told, take, &told_new, &there, &taken, said, sizeof said)) return (puts("nothing"), 2);
        FILE *f = fopen(argv[5], "wb");
        fwrite(out, 1, size, f);
        fclose(f);
        printf("told %u there %u taken %u\n%s", told_new, there, taken, said);
        return 0;
    }
    if (argc >= 3 && !strcmp(argv[1], "start")) {
        nx2_fit_start(argv[2], 0);
        return 0;
    }
    const int balance = argc >= 8 && !strcmp(argv[1], "balance");
    if (argc >= 4 && (!strcmp(argv[1], "run") || balance)) {
        int died = 0;
        u32 upto = 0;
        for (int k = 4; k < argc; k++) {
            if (!strcmp(argv[k], "died")) died = 1;
            if (!strcmp(argv[k], "upto") && k + 1 < argc) upto = (u32)atoi(argv[++k]);
        }
        nx2_fit_start(argv[2], 0);
        // (as main.c: the game is told of <folder>/told if it is there; as game.c: the table is the mods folder's if it is there)
        {
            FILE *t = fopen(nx2_file("told"), "rb");
            unsigned long long mb = 0;
            nx2_told_from = 0, nx2_told_mb = 6600;
            if (t) {
                if (fscanf(t, "%llu", &mb) == 1 && mb >= 512) nx2_told_mb = (u32)mb, nx2_told_from = 3;
                fclose(t);
            }
        }
        char path[600];
        const char *name = getenv("NX2_TABLE_NAME") ? getenv("NX2_TABLE_NAME") : "Product.Nin_Ounce_NVN2.HeapDef.byml.zs";
        snprintf(path, sizeof path, "%s/System/HeapSize/%s", argv[2], name);
        u64 raw_size = 0, size = 0;
        u8 *raw = whole(path, &raw_size);
        int loose = raw != NULL;
        if (!raw) raw = whole(getenv("NX2_GAME_TABLE"), &raw_size);  // (the game's own, as the NUP has it; here: any file that stands for it)
        if (!raw) return (fprintf(stderr, "no table\n"), 1);
        static u8 keep[1 << 20];
        memcpy(keep, raw, raw_size);
        size = raw_size;
        u8 *t = unpacked(raw, &size);
        nx2_fit_table_is(t, size, keep, raw_size, loose, name);
        printf("(the run: told %u from %u; the table %s, %llu bytes)\n", nx2_told_mb, nx2_told_from, loose ? "of the mods folder" : "the game's own", (unsigned long long)raw_size);
        measured(argv[3]);
        if (balance) {
            Nx2FitMiss miss = {0, strtoull(argv[5], NULL, 10), strtoull(argv[6], NULL, 10), (u32)atoi(argv[7]), {0}};
            snprintf(miss.name, sizeof miss.name, "%s", argv[4]);
            for (u32 i = 0; i < n; i++) if (!strcmp(m[i].name, miss.name)) miss.heap = m[i].at;
            if (mapped || torn || looks < 10) return 0;
            nx2_fit_balance(m, n, &miss, looks - 10, seconds);
            nx2_fit_balance(m, n, &miss, looks, seconds);
            if (argc > 8 && !strcmp(argv[8], "cancel")) nx2_fit_cancel_balance();
            return 0;
        }
        if (upto && upto < looks) looks = upto;
        for (u32 k = 1; k <= looks; k++) {
            nx2_fit_looked(k);
            if (mapped && (k % 10 == 0)) nx2_fit_propose(m, n, torn, k, k, mapped, apart, nx2_told_mb, nx2_told_from, 0);
        }
        if (died) {
            nx2_fit_died(looks, mapped != 0);
            if (mapped) nx2_fit_propose(m, n, torn, looks, seconds, mapped, apart, nx2_told_mb, nx2_told_from, 1);
        }
        return 0;
    }
    if (argc >= 5 && !strcmp(argv[1], "own")) {  // fittest own <main image> <hex size of its code> <build id>: the changes made by rule, then the folder taken
        FILE *f = fopen(argv[2], "rb");  // (a game's code: far more than whole() holds)
        if (!f) return 1;
        fseek(f, 0, SEEK_END);
        const u64 size = (u64)ftell(f);
        u8 *img = malloc(size ? size : 1);
        rewind(f);
        if (!img || fread(img, 1, size, f) != size) return 1;
        fclose(f);
        const u64 text = strtoull(argv[3], NULL, 16);
        nx2_own_patches("main", img, size, text, argv[4]);
        if (argc == 6) {
            nx2_fit_start(argv[5], 0);
            char path[600];
            snprintf(path, sizeof path, "%s/System/HeapSize/Product.Nin_Ounce_NVN2.HeapDef.byml.zs", argv[5]);
            u64 n = 0;
            u8 *table = whole(path, &n);
            if (table) {
                table = unpacked(table, &n);
                nx2_measured_table(table, n, img, text);
            }
            printf("measured oot=%d totk=%d\n", nx2_auto_oot, nx2_auto_totk);
        }
        free(img);
        printf("folder %s\n", nx2_patch_folder());
        return 0;
    }
    if (argc >= 4 && !strcmp(argv[1], "tableis")) {  // fittest tableis <table, unpacked> <its name>: a run with the game's own table (kept for the first table's rule)
        u64 size = 0;
        u8 *t = whole(argv[2], &size);
        if (!t) return 1;
        nx2_fit_table_is(t, size, t, size, 0, argv[3]);
        return 0;
    }
    if (argc >= 4 && !strcmp(argv[1], "trial")) {  // fittest trial <mods folder> <seconds> [died] [blind]: a start, then the game runs so long with a table on trial
        int died = 0, blind = 0;
        for (int k = 4; k < argc; k++) died |= !strcmp(argv[k], "died"), blind |= !strcmp(argv[k], "blind");
        const u32 run = (u32)atoi(argv[3]);
        nx2_fit_start(argv[2], 0);
        for (u32 k = 0; k <= run; k++) blind ? nx2_fit_ran(k) : nx2_fit_looked(k);
        for (int k = 4; k < argc; k++) {
            if (!strcmp(argv[k], "gameshare")) nx2_fit_gameshare(0x2a2, 1000000);
            if (!strcmp(argv[k], "stale")) nx2_fit_gameshare(0x2a2, 2000000001ull);
            if (!strcmp(argv[k], "other")) nx2_fit_gameshare(0x2a3, 1000000);
        }
        if (died) nx2_fit_died(blind ? 0 : run, 0);
        return 0;
    }
    if (argc >= 3 && !strcmp(argv[1], "patch")) {  // fittest patch <seconds the game runs> [died] [short]: a start with changes to the code that may be on trial
        int died = 0, ran_short = 0;
        for (int k = 3; k < argc; k++) died |= !strcmp(argv[k], "died"), ran_short |= !strcmp(argv[k], "short");
        const u32 run = (u32)atoi(argv[2]);
        printf("folder %s\n", nx2_patch_folder());
        for (u32 k = 0; k <= run; k++) nx2_patch_looked(k);
        if (died) nx2_patch_died(run, ran_short);
        return 0;
    }
    return 1;
}
