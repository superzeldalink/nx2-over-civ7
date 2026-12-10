# makes the changed copies of four loader sources (exact replacements, each must match once), for a diff
import sys
B = sys.argv[1]
def change(name, pairs):
    p = B + '/' + name
    s = open(p).read()
    for old, new in pairs:
        assert s.count(old) == 1, (name, old[:60], s.count(old))
        s = s.replace(old, new)
    open(p, 'w').write(s)

# ---- peek.c: <folder>/opens
change('peek.c', [
('#include <string.h>\n#include <switch.h>\n', '#include <stdio.h>\n#include <string.h>\n#include <switch.h>\n'),
('void *nx2_peek_override(const char *name) {\n    if (!nx2_debug) return NULL;\n', r'''// <folder>/opens (without <folder>/debug): of the files the game opens, only those it is refused are said, with their path, and
// those whose path holds the word in the file (an empty file: none). Every fifty looks one line says how many files were opened,
// the last one's path, and how much was read of the game's files off the card: a game that stays at a loading screen says so
// whether it still opens and reads, or waits for something else. (A game stayed black after a save was loaded, 2026-12-10: its
// player's heap was made and ended within seconds, and nothing in the log said whether a file had been refused it.)
#define ENTRY_TYPE "_ZN2nn2fs12GetEntryTypeEPNS0_18DirectoryEntryTypeEPKc"
enum { PATH = 200 };
static void *real_entry;
static int opens_on;
static char opens_word[32];
static u32 opens_n, opens_refused, entries_refused, opens_word_said, opens_said_at;
static char opens_last[PATH];
u64 nx2_rom_reads, nx2_rom_kb, nx2_rom_ms;  // (game.c: the reads of the game's own files, counted there)

static void copy_path(char *to, const char *from) {
    u32 k = 0;
    if (from)
        for (; k < PATH - 1 && from[k]; k++) to[k] = (from[k] >= 32 && from[k] < 127) ? from[k] : '?';
    to[k] = 0;
}
static int holds(const char *path, const char *word) {
    if (!path || !word[0]) return 0;
    for (const char *p = path; *p; p++) {
        u32 k = 0;
        while (word[k] && p[k] == word[k]) k++;
        if (!word[k]) return 1;
    }
    return 0;
}
static u32 open_file_quiet(void *handle, const char *path, int mode) {
    u32 (*f)(void *, const char *, int) = real(OPEN_FILE, &real_open);
    const u32 rc = f ? f(handle, path, mode) : 0x202;
    const u32 n = __atomic_add_fetch(&opens_n, 1, __ATOMIC_RELAXED);
    copy_path(opens_last, path);  // (two threads at once may mix two paths here: it is only for the line of every fifty looks)
    if (rc) {
        if (__atomic_add_fetch(&opens_refused, 1, __ATOMIC_RELAXED) <= 400) {
            char p[PATH];
            copy_path(p, path);
            nx2_log("[opens] nn::fs::OpenFile \"%s\" (mode %u) is refused: %x (the game's open number %u)\n", p, (u64)mode, (u64)rc, (u64)n);
        }
    } else if (holds(path, opens_word) && __atomic_add_fetch(&opens_word_said, 1, __ATOMIC_RELAXED) <= 200) {
        char p[PATH];
        copy_path(p, path);
        nx2_log("[opens] nn::fs::OpenFile \"%s\" (mode %u): opened (the game's open number %u)\n", p, (u64)mode, (u64)n);
    }
    return rc;
}
static u32 entry_type_quiet(void *type, const char *path) {
    u32 (*f)(void *, const char *) = real(ENTRY_TYPE, &real_entry);
    const u32 rc = f ? f(type, path) : 0x202;
    if (rc && __atomic_add_fetch(&entries_refused, 1, __ATOMIC_RELAXED) <= 200) {
        char p[PATH];
        copy_path(p, path);
        nx2_log("[opens] nn::fs::GetEntryType \"%s\" is refused: %x\n", p, (u64)rc);
    }
    return rc;
}
void nx2_opens_say(int look) {  // (loader.c's watch thread, every fifty looks)
    if (!opens_on) return;
    const u32 n = __atomic_load_n(&opens_n, __ATOMIC_RELAXED);
    char p[PATH];
    copy_path(p, opens_last);
    nx2_log("[opens] look %d: %u files opened so far (%u since the last such line), %u refused, %u asked of and not there; the last opened: \"%s\"\n",
            (s64)look, (u64)n, (u64)(n - opens_said_at), (u64)__atomic_load_n(&opens_refused, __ATOMIC_RELAXED),
            (u64)__atomic_load_n(&entries_refused, __ATOMIC_RELAXED), p);
    nx2_log("[opens] look %d: of the game's own files, %u reads off the card so far, %u MB, %u s spent in them\n", (s64)look,
            __atomic_load_n(&nx2_rom_reads, __ATOMIC_RELAXED), __atomic_load_n(&nx2_rom_kb, __ATOMIC_RELAXED) >> 10,
            __atomic_load_n(&nx2_rom_ms, __ATOMIC_RELAXED) / 1000);
    opens_said_at = n;
}

void *nx2_peek_override(const char *name) {
    static int looked;
    if (!looked) {  // (as the modules are bound, on the port's own thread: the C library may be used here)
        looked = 1;
        FILE *f = fopen(NX2_F("opens"), "rb");
        if (f) {
            size_t got = fread(opens_word, 1, sizeof opens_word - 1, f);
            while (got && (opens_word[got - 1] == 10 || opens_word[got - 1] == 13 || opens_word[got - 1] == ' ')) got--;
            opens_word[got] = 0;
            fclose(f);
            opens_on = 1;
            nx2_log("[opens] <folder>/opens is there: the files the game is refused are said, and those with \"%s\" in their path\n", opens_word);
        }
    }
    if (!nx2_debug) {
        if (!opens_on) return NULL;
        if (!strcmp(name, OPEN_FILE)) return open_file_quiet;
        if (!strcmp(name, ENTRY_TYPE)) return entry_type_quiet;
        return NULL;
    }
'''),
])

# ---- game.c: the reads of the game's own files are counted
change('game.c', [
('''                    const u64 ms = armTicksToNs(armGetSystemTick() - began) / 1000000;
                    static u32 slow;
''', '''                    const u64 ms = armTicksToNs(armGetSystemTick() - began) / 1000000;
                    {
                        extern u64 nx2_rom_reads, nx2_rom_kb, nx2_rom_ms;  // (peek.c: said every fifty looks, with <folder>/opens)
                        __atomic_fetch_add(&nx2_rom_reads, 1, __ATOMIC_RELAXED);
                        __atomic_fetch_add(&nx2_rom_kb, take >> 10, __ATOMIC_RELAXED);
                        __atomic_fetch_add(&nx2_rom_ms, ms, __ATOMIC_RELAXED);
                    }
                    static u32 slow;
'''),
])

# ---- loader.c: the line of every fifty looks
change('loader.c', [
('''            if (RUNNING_ONLY && n >= 10 && n % 5 == 0) nx2_log("[watch] look %d\\n", (s64)n);
''', '''            if (RUNNING_ONLY && n >= 10 && n % 5 == 0) nx2_log("[watch] look %d\\n", (s64)n);
            {
                extern void nx2_opens_say(int look);  // (peek.c: with <folder>/opens, the files opened and read so far)
                if (n >= 10 && n % 50 == 0) nx2_opens_say(n);
            }
'''),
])

# ---- heaps.c: <folder>/heapsay
change('heaps.c', [
('''    u32 last;                            // (the look it was last in the tree at)
    char name[NAME];
} Heap;
''', '''    u32 last;                            // (the look it was last in the tree at)
    u32 said_n;                          // (<folder>/heapsay: the lines said of what it holds)
    u64 said;                            // (and the word that was last said of it)
    char name[NAME];
} Heap;
'''),
('''static Heap *entry(u64 at, u64 start, u64 size, u64 parent, u64 vtable, u64 name_at, u32 depth) {
''', '''// <folder>/heapsay: the heaps whose name begins with one of the words in the file (one a line, 8 at most) have their coming, what
// they hold and their going said in the log as it happens, with the look and the second; a line that begins with '>' names one
// heap of which is said, each time it grows by 8 MB, how far the heaps inside it reach. (An actor's heap that is made and ended
// within seconds is otherwise only a row "seen 2" in heaps.txt, and nothing ties it to the log's other lines: a game's player,
// 2026-12-10. Of a heap of the kind not read here the first word kept is taken as where its use ends: it was so for those.)
enum { SAY = 8 };
static char say[SAY][24], say_parent[NAME];
static u32 say_n;
static u64 say_far;
static int said_name(const char *name) {
    for (u32 k = 0; k < say_n; k++) {
        u32 c = 0;
        while (say[k][c] && name[c] == say[k][c]) c++;
        if (!say[k][c]) return 1;
    }
    return 0;
}
static u64 seconds(void) { return armTicksToNs(armGetSystemTick() - started) / 1000000000ull; }
static void say_read(void) {
    FILE *f = fopen(NX2_F("heapsay"), "rb");
    if (!f) return;
    char line[64];
    while (fgets(line, sizeof line, f)) {
        u32 n = 0;
        while (line[n] && line[n] != 10 && line[n] != 13) n++;
        line[n] = 0;
        if (line[0] == '>' && n > 1 && n < NAME) memcpy(say_parent, line + 1, n);
        else if (n && n < 24 && say_n < SAY && line[0] != '>') memcpy(say[say_n++], line, n + 1);
    }
    fclose(f);
    nx2_log("[heaps] <folder>/heapsay is there: %u beginnings of names are followed in the log, and what is inside \\"%s\\"\\n", (u64)say_n, say_parent);
}

static Heap *entry(u64 at, u64 start, u64 size, u64 parent, u64 vtable, u64 name_at, u32 depth) {
'''),
('''    name_read(name_at, h->name);
    if (h == &heaps[nheaps]) __atomic_store_n(&nheaps, nheaps + 1, __ATOMIC_RELEASE);
    return h;
''', '''    name_read(name_at, h->name);
    if (say_n && said_name(h->name))
        nx2_log("[heaps] look %u, %u s: \\"%s\\" is there: %u KB at %x, in the heap at %x\\n", (u64)looks_done + 1, seconds(), h->name, size >> 10, start, parent);
    if (h == &heaps[nheaps]) __atomic_store_n(&nheaps, nheaps + 1, __ATOMIC_RELEASE);
    return h;
'''),
('''        if (h) {
            h->gone = 0, h->seen++, h->last = looks_done + 1;
            if (exp_look(h, NULL, NULL, NULL))
                h->exp = 1, h->looks++;
            else if (h->exp)
                torn++;
        }
''', '''        if (h) {
            const int back = h->seen && h->last != looks_done;  // (in the tree again after a look it was not in)
            h->gone = 0, h->seen++, h->last = looks_done + 1;
            if (exp_look(h, NULL, NULL, NULL))
                h->exp = 1, h->looks++;
            else if (h->exp)
                torn++;
            if (say_n && said_name(h->name)) {
                if (back) nx2_log("[heaps] look %u, %u s: \\"%s\\" (%u KB at %x) is there again\\n", (u64)looks_done + 1, seconds(), h->name, size >> 10, start);
                if (!h->exp && h->words[0] != h->said && h->words[0] >= start && h->words[0] <= start + size && h->said_n < 24) {
                    h->said = h->words[0], h->said_n++;
                    nx2_log("[heaps] look %u, %u s: \\"%s\\" (%u KB at %x) holds %u KB\\n", (u64)looks_done + 1, seconds(), h->name, size >> 10, start,
                            (h->words[0] - start) >> 10);
                }
            }
        }
'''),
('''    looks_done++;
    if (torn) looks_torn++;
}
''', '''    if (say_n)
        for (u32 k = 0; k < nheaps; k++)
            if (heaps[k].gone && heaps[k].last == looks_done && said_name(heaps[k].name))
                nx2_log("[heaps] look %u, %u s: \\"%s\\" (%u KB at %x) is gone; it was there at %u looks%s\\n", (u64)looks_done + 1, seconds(), heaps[k].name,
                        heaps[k].size >> 10, heaps[k].start, (u64)heaps[k].seen, torn ? " (this look did not hold together)" : "");
    if (say_parent[0])
        for (u32 k = 0; k < nheaps; k++) {
            if (heaps[k].gone || strcmp(heaps[k].name, say_parent)) continue;
            u64 held = 0, far = 0;
            u32 n = 0;
            for (u32 c = 0; c < nheaps; c++)
                if (!heaps[c].gone && heaps[c].parent == heaps[k].at && heaps[c].start >= heaps[k].start) {
                    held += heaps[c].size, n++;
                    if (heaps[c].start + heaps[c].size - heaps[k].start > far) far = heaps[c].start + heaps[c].size - heaps[k].start;
                }
            if (far >= say_far + (8u << 20) || (!say_far && far)) {
                say_far = far;
                nx2_log("[heaps] look %u, %u s: \\"%s\\" (%u KB) has %u heaps inside it of %u KB together; the furthest ends %u KB in\\n", (u64)looks_done + 1,
                        seconds(), heaps[k].name, heaps[k].size >> 10, (u64)n, held >> 10, far >> 10);
            }
            break;
        }
    looks_done++;
    if (torn) looks_torn++;
}
'''),
('''static void run(void *arg) {
    (void)arg;
    started = armGetSystemTick();
''', '''static void run(void *arg) {
    (void)arg;
    started = armGetSystemTick();
    say_read();
'''),
])
print('changed')
