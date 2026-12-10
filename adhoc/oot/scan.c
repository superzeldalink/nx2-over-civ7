#include <stdio.h>
#include <stdint.h>
#include <string.h>
#include <stdlib.h>
typedef uint8_t u8; typedef uint32_t u32; typedef uint64_t u64; typedef int64_t s64; typedef int32_t s32;
static u32 r32(const u8 *p) { u32 v; memcpy(&v, p, 4); return v; }
static u64 r64(const u8 *p) { u64 v; memcpy(&v, p, 8); return v; }
static u32 byml_get(const u8 *b, u64 size, u64 map, const char *key, u32 *value) {
    const u64 keys = r32(b + 4);
    if (map + 4 > size || b[map] != 0xC1 || keys + 4 > size || b[keys] != 0xC2) return 0;
    const u32 n = r32(b + map) >> 8, nkeys = r32(b + keys) >> 8;
    for (u32 k = 0; k < n && map + 12 + 8ull * k <= size; k++) {
        const u32 w = r32(b + map + 4 + 8 * k), index = w & 0xFFFFFF;
        if (index >= nkeys || keys + 8 + 4ull * index > size) continue;
        const u64 at = keys + r32(b + keys + 4 + 4 * index);
        if (at < size && !strncmp((const char *)b + at, key, size - at) ) {
            *value = r32(b + map + 8 + 8 * k);
            return w >> 24;
        }
    }
    return 0;
}
// (a BYML integer entry decoded to signed KB: 1 if an integer type, 0 otherwise)
static int byml_size_kb(const u8 *b, u64 size, u32 kind, u32 v, s64 *out) {
    if (kind == 0xD1) {
        *out = (s32)v;
        return 1;
    }
    if (kind == 0xD3) {
        *out = (s64)(u64)v;
        return 1;
    }
    if (kind == 0xD4 && (u64)v + 8 <= size) {
        *out = (s64)r64(b + v);
        return 1;
    }
    if (kind == 0xD5 && (u64)v + 8 <= size) {
        const u64 raw = r64(b + v);
        if (raw > (u64)INT64_MAX) return 0;
        *out = (s64)raw;
        return 1;
    }
    return 0;
}
// (walk a HeapDef.byml Heaps map once: VirtualAddressMemory Size in KB, sum of top-level fixed heaps, and count of non-Reserved auto-sized top-level heaps)
static void byml_scan_heaps(const u8 *b, u64 size, u64 map, u64 *vam_kb, u64 *fixed_kb, u32 *auto_heaps) {
    const u64 keys = r32(b + 4);
    if (map + 4 > size || b[map] != 0xC1 || keys + 4 > size || b[keys] != 0xC2) return;
    const u32 n = r32(b + map) >> 8, nkeys = r32(b + keys) >> 8;
    for (u32 k = 0; k < n && map + 12 + 8ull * k <= size; k++) {
        const u32 w = r32(b + map + 4 + 8 * k), entry_kind = w >> 24, index = w & 0xFFFFFF;
        if (entry_kind != 0xC1 || index >= nkeys || keys + 8 + 4ull * index > size) continue;
        const u64 at = keys + r32(b + keys + 4 + 4 * index);
        if (at >= size) continue;
        const u32 entry_val = r32(b + map + 8 + 8 * k);
        u32 sv = 0, pv = 0;
        const u32 sk = byml_get(b, size, entry_val, "Size", &sv);
        s64 sz_kb = 0;
        if (!byml_size_kb(b, size, sk, sv, &sz_kb)) continue;
        const int is_vam = (size - at > 20) && !memcmp(b + at, "VirtualAddressMemory", 21);
        if (is_vam) {
            if (sz_kb > 0) *vam_kb = (u64)sz_kb;
        } else if (!byml_get(b, size, entry_val, "Parent", &pv)) {
            if (sz_kb > 0 && (u64)sz_kb < (64ull << 20)) {
                *fixed_kb += (u64)sz_kb;
            } else if (sz_kb < 0) {
                const int is_reserved = (size - at > 8) && !memcmp(b + at, "Reserved", 9);
                if (!is_reserved) (*auto_heaps)++;
            }
        }
    }
}
int main(int argc, char **argv) {
    FILE *f = fopen(argv[1], "rb"); static u8 b[1 << 20]; u64 size = fread(b, 1, sizeof b, f); fclose(f);
    u32 v = 0, auto_heaps = 0; u64 kb = 0, fixed_kb = 0;
    const u64 root = r32(b + 12);
    if (byml_get(b, size, root, "Heaps", &v) == 0xC1) byml_scan_heaps(b, size, v, &kb, &fixed_kb, &auto_heaps);
    const u64 apart = kb >> 10, fixed = (fixed_kb + 1023) >> 10;
    printf("%s: apart %llu MB, fixed %llu MB, auto %u\n", argv[1], (unsigned long long)apart, (unsigned long long)fixed, auto_heaps);
    // main.c's figure, for what the loader had to give in the last run (heap_given 5966 MB, 5969 MB free at the start)
    for (u64 given = 5900; given <= 6030; given += 66) {
        const u64 slack = 64; u64 most = 8992;
        if (given + apart < most + slack) most = (given + apart - slack) & ~1ull;
        if (apart >= 1024) { u64 capped = (given + apart - 768) & ~1ull; if (capped < most) most = capped; }
        if (apart >= 1024 && fixed && !auto_heaps && given < most) {
            u64 min_most = fixed + 128 + apart, want = given - slack, fit = ((min_most > want ? min_most : want) + 1) & ~1ull;
            if (fit < most) most = fit;
        }
        const u64 heap = most - apart;
        printf("  given %llu: told %llu, heap %llu (fixed + %lld), left for its mappings %lld MB (apart %llu)\n", (unsigned long long)given,
               (unsigned long long)most, (unsigned long long)heap, (long long)heap - (long long)fixed, (long long)given - (long long)heap, (unsigned long long)apart);
    }
    return 0;
}
