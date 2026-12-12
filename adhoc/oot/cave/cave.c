// cave.c: the loader's texhalf.c put into OoT's own code, for the emulator (which runs the game without the loader).
// The game's calls of nn::util::RelocationTable::Relocate (through its link at main+0x3c424f0) are sent to cave_entry,
// which makes the file's textures smaller and then goes on to the SDK's Relocate with the table's (maybe new) place.
#define NX2_TEXHALF_TEST
#define NX2_TEXHALF_CAVE
#include "texhalf.c"  // (built with -I <workspace>/nx2-flow/loader/runtime)

void *cave_texhalf(u8 *t) {
    if (r32(t) != SIG_RLT) return t;
    u8 *moved = nx2_texhalf_file(t - r32(t + 4), 512);
    return moved ? moved : t;
}

__asm__(".section .text.entry,\"ax\"\n"
        ".global cave_entry\n"
        "cave_entry:\n"
        "  stp x29, x30, [sp, #-16]!\n"
        "  mov x29, sp\n"
        "  bl cave_texhalf\n"
        "  ldp x29, x30, [sp], #16\n"
        "  b relocate_link\n");
