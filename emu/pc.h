// What the loader gives heaps.c and fit.c, on the PC: the log to the screen, the game's folder from $NX2_FOLDER.
#include <stdarg.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
u64 nx2_game_title_id = 0x0400486024dec000ull;
char nx2_game_display_version[16];
u32 nx2_game_cfg_mb;
u32 nx2_told_mb = 7654, nx2_told_from = 3, nx2_game_apart_mb = 2802;
const char *nx2_file(const char *name) {
    static char b[8][400];
    static int n;
    char *p = b[n++ & 7];
    const char *folder = getenv("NX2_FOLDER");
    snprintf(p, 400, "%s/%s", folder ? folder : ".", name);
    return p;
}
void nx2_log(const char *fmt, ...) {  // the loader's: %s %x %u %d %p %c, every one a 64-bit argument
    va_list ap;
    va_start(ap, fmt);
    for (const char *c = fmt; *c; c++) {
        if (*c != '%') {
            putchar(*c);
            continue;
        }
        c++;
        if (*c == 's') fputs(va_arg(ap, const char *), stdout);
        else if (*c == 'x' || *c == 'p') printf("%llx", (unsigned long long)va_arg(ap, u64));
        else if (*c == 'u') printf("%llu", (unsigned long long)va_arg(ap, u64));
        else if (*c == 'd') printf("%lld", (long long)va_arg(ap, s64));
        else if (*c == 'c') putchar((int)va_arg(ap, u64));
    }
    va_end(ap);
}
// (census.c's, for allocs.c: the caller as it was given)
u32 nx2_mem_callers(u64 back, u64 frame, u64 *out, u32 most) {
    (void)frame;
    for (u32 k = 0; k < most; k++) out[k] = k ? 0 : back;
    return 1;
}
void nx2_mem_callers_text(const u64 *from, u32 n, char *line, u32 room) {
    (void)n;
    snprintf(line, room, "main+%llx", (unsigned long long)from[0]);
}
