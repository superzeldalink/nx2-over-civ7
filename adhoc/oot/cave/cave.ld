ENTRY(cave_entry)
SECTIONS {
  . = 0x3c46300;
  .text : { *(.text.entry) *(.text*) *(.rodata*) }
  relocate_link = 0x3c424f0;
  /DISCARD/ : { *(.comment) *(.eh_frame*) *(.note*) }
}
