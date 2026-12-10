// memtest.c: the loader's reader of heaps (runtime/heaps.c, the file itself) run on this PC over the memory of a game that runs
// somewhere else (an emulator with a way to read its guest's memory): the same tree, the same figures, the same heaps.txt as on the
// console, from a game that was given all the memory it asked for.
//   NX2_FOLDER=<out> memtest [--looks N] [--wait S] [--fresh] [--within MB] [--title HEX] <helper> [its arguments]
// (--within: the first heap is looked for in that much of the game's heap, 256 MB if not given; 0: in all of it, the loader's own way)
// The helper is a program that knows the other side; it is spoken to over its standard input and output:
//   "regions\n"            -> lines "heap <at> <size>", "image <name> <at> <size> <module's start>", "other <at> <size>" (hex), then "end"
//   "read <at> <size>\n"   -> "ok\n" and <size> bytes, or "no\n" (hex)
//   "pause\n", "go\n"      -> "ok\n" or "no\n" (the game stopped for a look, where the other side can)
// Nothing is copied whole: the guest's regions are kept as addresses only, at the guest's own addresses (the reader follows the
// game's pointers as they are), and a piece of 64 KB is fetched when the reader first touches it. Before each look all of it is
// forgotten again. `--fresh` also reads every free block whole (the check of never-written pages): that fetches most of the heap.
//   gcc -O1 -g -w -DNX2_LOADER -Istubs -I. -I<loader>/runtime -DHEAPS_C='"<loader>/runtime/heaps.c"' -o memtest memtest.c <loader>/runtime/fit.c <loader>/runtime/allocs.c
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <signal.h>
#include <sys/mman.h>
#include <sys/stat.h>
#include <sys/wait.h>
#include <time.h>
#include <unistd.h>

#include <switch.h>

#include "nx2.h"
#include "pc.h"
#include HEAPS_C

#ifndef MAP_FIXED_NOREPLACE
#define MAP_FIXED_NOREPLACE 0x100000
#endif
enum { HEAP = 1, IMAGE = 2, OTHER = 3, PIECE = 0x10000, REGIONS = 512 };
typedef struct {
    u64 at, size, base;
    int kind;
    char name[32];
} Region;
static Region regions[REGIONS];
static u32 region_n;
static int to_helper = -1, from_helper = -1;
static u64 fetched, fetches, refused;

static const Region *region_of(u64 at) {
    for (u32 k = 0; k < region_n; k++)
        if (at >= regions[k].at && at - regions[k].at < regions[k].size) return &regions[k];
    return NULL;
}
static void all_out(const char *s, u64 n) {
    while (n) {
        const ssize_t w = write(to_helper, s, n);
        if (w <= 0) {
            if (w < 0 && errno == EINTR) continue;
            _exit(3);
        }
        s += w, n -= (u64)w;
    }
}
static int all_in(char *b, u64 n) {
    while (n) {
        const ssize_t r = read(from_helper, b, n);
        if (r <= 0) {
            if (r < 0 && errno == EINTR) continue;
            return 0;
        }
        b += r, n -= (u64)r;
    }
    return 1;
}
static int line_in(char *b, u32 room) {  // (a byte at a time: what follows a line may be bytes that aren't text)
    u32 n = 0;
    for (;;) {
        char c;
        if (!all_in(&c, 1)) return 0;
        if (c == '\n') break;
        if (n + 1 < room) b[n++] = c;
    }
    b[n] = 0;
    return 1;
}
static void hex_put(char *out, u64 v) {  // (no C library's formatting inside the handler of a fault)
    char t[17];
    int n = 0;
    do t[n++] = "0123456789abcdef"[v & 15], v >>= 4;
    while (v);
    while (n) *out++ = t[--n];
    *out = 0;
}
static int asked(const char *word) {
    char b[64];
    all_out(word, strlen(word)), all_out("\n", 1);
    return line_in(b, sizeof b) && !strcmp(b, "ok");
}

// A piece the reader touches for the first time: fetched from the other side, then left readable. A piece the other side doesn't
// give stays all zeros (counted). An address in no region is a fault of this program's own.
static void fault(int sig, siginfo_t *si, void *ctx) {
    (void)sig, (void)ctx;
    const u64 at = (u64)si->si_addr;
    const Region *r = region_of(at);
    if (!r) {
        signal(SIGSEGV, SIG_DFL);
        return;
    }
    u64 from = at & ~(u64)(PIECE - 1), to = from + PIECE;
    if (from < r->at) from = r->at;
    if (to > r->at + r->size) to = r->at + r->size;
    if (mprotect((void *)from, to - from, PROT_READ | PROT_WRITE)) _exit(4);
    char line[64] = "read ", *p = line + 5;
    hex_put(p, from), p += strlen(p), *p++ = ' ';
    hex_put(p, to - from), p += strlen(p), *p++ = '\n';
    all_out(line, (u64)(p - line));
    char answer[16];
    if (!line_in(answer, sizeof answer)) _exit(5);
    if (answer[0] == 'o' && answer[1] == 'k') {
        if (!all_in((char *)from, to - from)) _exit(5);
        fetched += to - from, fetches++;
    } else
        refused++;
    mprotect((void *)from, to - from, PROT_READ);
}
static void forget(void) {  // (everything fetched so far: the next touch fetches it as it is then)
    for (u32 k = 0; k < region_n; k++) {
        if (regions[k].kind != HEAP) continue;
        madvise((void *)regions[k].at, regions[k].size, MADV_DONTNEED);
        mprotect((void *)regions[k].at, regions[k].size, PROT_NONE);
    }
    ok_lo = ok_hi = 0;
}

int nx2_where(u64 host, const char **module, u64 *offset) {
    const Region *r = region_of(host);
    if (!r || r->kind != IMAGE) return 0;
    *module = r->name, *offset = host - r->base;
    return 1;
}
static u64 heap_at, heap_size;
void nx2_heap_game(u64 *base, u64 *size) { *base = heap_at, *size = heap_size; }
u32 svcQueryMemory(MemoryInfo *mi, u32 *pi, u64 at) {
    (void)pi;
    const Region *r = region_of(at);
    if (!r) {  // (nothing there: up to the next region, as the kernel says it)
        u64 next = ~0ull;
        for (u32 k = 0; k < region_n; k++)
            if (regions[k].at > at && regions[k].at < next) next = regions[k].at;
        const u64 from = at & ~0xFFFull;
        *mi = (MemoryInfo){from, next == ~0ull ? 0x1000 : next - from, 0, 0, 0, 0, 0, 0};
        return 0;
    }
    *mi = (MemoryInfo){r->at, r->size, r->kind == HEAP ? MemType_Heap : 3, 0, r->kind == HEAP ? Perm_Rw : Perm_R, 0, 0, 0};
    return 0;
}

// The first heap, looked for in the start of the game's heap only (the loader's own root_find looks at every page of it, which here
// would fetch all of it; on the consoles it was 36 to 96 MB in). The same rule: an object at the start of its own memory, with no
// parent, its table of functions in the game's code, of 64 MB and more and inside the game's heap; the largest such.
static u64 root_near(u64 span) {
    u64 best = 0, best_size = 0;
    for (u64 q = heap_at; q + 0x100 <= heap_at + span; q += 0x1000) {
        const volatile u64 *w = (const volatile u64 *)q;
        if (w[5] != q || w[7]) continue;
        const u64 sz = w[6];
        if (sz < (64ull << 20) || sz > heap_at + heap_size - q) continue;
        const char *m = "?";
        u64 o = w[0];
        if (!nx2_where(w[0], &m, &o)) continue;
        if (sz > best_size) best = q, best_size = sz;
    }
    return best;
}

static void helper_start(char **argv) {
    int down[2], up[2];
    if (pipe(down) || pipe(up)) exit((perror("pipe"), 1));
    const pid_t pid = fork();
    if (pid < 0) exit((perror("fork"), 1));
    if (!pid) {
        dup2(down[0], 0), dup2(up[1], 1);
        close(down[0]), close(down[1]), close(up[0]), close(up[1]);
        execvp(argv[0], argv);
        perror(argv[0]);
        _exit(127);
    }
    close(down[0]), close(up[1]);
    to_helper = down[1], from_helper = up[0];
    signal(SIGPIPE, SIG_IGN);
}
static int regions_read(void) {
    char b[256];
    all_out("regions\n", 8);
    for (;;) {
        if (!line_in(b, sizeof b)) return 0;
        if (!strcmp(b, "end")) break;
        if (region_n >= REGIONS) continue;
        Region *r = &regions[region_n];
        unsigned long long at = 0, size = 0, base = 0;
        char name[32] = "";
        if (sscanf(b, "heap %llx %llx", &at, &size) == 2) r->kind = HEAP;
        else if (sscanf(b, "image %31s %llx %llx %llx", name, &at, &size, &base) == 4) r->kind = IMAGE;
        else if (sscanf(b, "other %llx %llx", &at, &size) == 2) r->kind = OTHER;
        else {
            fprintf(stderr, "a line of the helper's that isn't understood: %s\n", b);
            continue;
        }
        if (!size || (at & 0xFFF) || (size & 0xFFF) || at < 0x10000 || at + size < at || at + size > (1ull << 46)) {
            fprintf(stderr, "a region that can't be kept here: %s\n", b);
            continue;
        }
        r->at = at, r->size = size, r->base = base;
        memcpy(r->name, name, sizeof r->name);
        if (mmap((void *)r->at, r->size, PROT_NONE, MAP_PRIVATE | MAP_ANONYMOUS | MAP_NORESERVE | MAP_FIXED_NOREPLACE, -1, 0) != (void *)r->at) {
            fprintf(stderr, "the addresses %llx..%llx aren't free in this program (%s): %s\n", at, at + size, strerror(errno), b);
            continue;
        }
        region_n++;
    }
    return 1;
}

int main(int argc, char **argv) {
    u32 looks = 1, wait_s = 0, within_mb = 256;
    int fresh = 0, a = 1;
    for (; a < argc && argv[a][0] == '-' && argv[a][1] == '-'; a++) {
        if (!strcmp(argv[a], "--fresh")) fresh = 1;
        else if (!strcmp(argv[a], "--looks") && a + 1 < argc) looks = (u32)strtoul(argv[++a], NULL, 10);
        else if (!strcmp(argv[a], "--wait") && a + 1 < argc) wait_s = (u32)strtoul(argv[++a], NULL, 10);
        else if (!strcmp(argv[a], "--within") && a + 1 < argc) within_mb = (u32)strtoul(argv[++a], NULL, 10);
        else if (!strcmp(argv[a], "--title") && a + 1 < argc) nx2_game_title_id = strtoull(argv[++a], NULL, 16);
        else return (fprintf(stderr, "not known: %s\n", argv[a]), 1);
    }
    if (a >= argc) return (fprintf(stderr, "NX2_FOLDER=<out> memtest [--looks N] [--wait S] [--fresh] [--within MB] [--title HEX] <helper> [its arguments]\n"), 1);
    nx2_told_mb = 0, nx2_told_from = 0, nx2_game_apart_mb = 0;  // (nothing is told to this game by a loader)
    helper_start(argv + a);
    if (!regions_read()) return (fprintf(stderr, "the helper gave no list of regions\n"), 2);
    {
        stack_t ss = {.ss_sp = malloc(1 << 16), .ss_size = 1 << 16};
        sigaltstack(&ss, NULL);
        struct sigaction sa = {0};
        sa.sa_sigaction = fault, sa.sa_flags = SA_SIGINFO | SA_ONSTACK;
        sigemptyset(&sa.sa_mask);
        sigaction(SIGSEGV, &sa, NULL);
    }
    u32 heaps = 0, images = 0;
    for (u32 k = 0; k < region_n; k++) {
        if (regions[k].kind == IMAGE) images++;
        if (regions[k].kind != HEAP) continue;
        heaps++;
        if (regions[k].size > heap_size) heap_at = regions[k].at, heap_size = regions[k].size;  // (the game's heap: the largest of that kind)
    }
    printf("regions: %u (%u of the heap's kind, %u of the game's code); the game's heap: %llu MB at %llx\n", region_n, heaps, images,
           (unsigned long long)(heap_size >> 20), (unsigned long long)heap_at);
    if (!heap_size) return 2;
    lo = heap_at, hi = heap_at + heap_size;
    const u64 span = !within_mb || heap_size < ((u64)within_mb << 20) ? heap_size : (u64)within_mb << 20;
    root_at = span == heap_size ? root_find(heap_at, heap_size, 0x1000) : root_near(span);
    printf("the first heap: %llx (%llu MB into the game's heap; looked for in its first %llu MB, %llu MB fetched for that)\n", (unsigned long long)root_at,
           (unsigned long long)(root_at ? (root_at - heap_at) >> 20 : 0), (unsigned long long)(span >> 20), (unsigned long long)(fetched >> 20));
    if (!root_at) return 2;
    for (u32 k = 0; k < looks; k++) {
        if (k && wait_s) sleep(wait_s);
        const int paused = asked("pause");
        forget();
        const u64 before = fetched;
        const u32 torn_before = looks_torn;
        look();
        if (fresh) fresh_pass();
        if (paused) asked("go");
        printf("look %u: %u heaps known%s, %llu MB fetched for it%s\n", k + 1, (unsigned)nheaps, looks_torn != torn_before ? " (a torn reading: thrown away)" : "",
               (unsigned long long)((fetched - before) >> 20), paused ? ", the game stopped meanwhile" : "");
    }
    nx2_heaps_said("read from a game that runs elsewhere");
    file_write();
    printf("fetched in all: %llu MB in %llu pieces; %llu pieces the other side didn't give (read as zeros)\n", (unsigned long long)(fetched >> 20),
           (unsigned long long)fetches, (unsigned long long)refused);
    close(to_helper);
    return 0;
}
