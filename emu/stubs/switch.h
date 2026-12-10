// What the loader's files take from libnx, for running them on the PC (emu: tests of heaps.c and fit.c, never built into the loader).
#pragma once
#include <stddef.h>
#include <stdint.h>
typedef uint8_t u8; typedef uint16_t u16; typedef uint32_t u32; typedef uint64_t u64; typedef int32_t s32; typedef int64_t s64;
typedef struct { u64 addr, size; u32 type, attr, perm, a, b, c; } MemoryInfo;
enum { MemType_Heap = 5, Perm_R = 1, Perm_W = 2, Perm_Rw = 3, MemAttr_IsUncached = 8 };
#define R_FAILED(x) ((x) != 0)
#define R_SUCCEEDED(x) ((x) == 0)
u32 svcQueryMemory(MemoryInfo *mi, u32 *pi, u64 at);
static inline void svcSleepThread(u64 ns) { (void)ns; }
static inline u64 armGetSystemTick(void) { return 0; }
static inline u64 armTicksToNs(u64 t) { return t; }
typedef struct { int x; } Thread;
static inline u32 threadCreate(Thread *t, void (*f)(void *), void *a, void *s, u64 n, int p, int c) { (void)t, (void)f, (void)a, (void)s, (void)n, (void)p, (void)c; return 0; }
static inline u32 threadStart(Thread *t) { (void)t; return 0; }
