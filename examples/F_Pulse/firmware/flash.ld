MEMORY {
    FLASH (rx) : ORIGIN = 0x08000000, LENGTH = 64K
    SRAM (rw)  : ORIGIN = 0x20000000, LENGTH = 20K
}
SECTIONS {
    .text : { KEEP(*(.vectors)) *(.text*) *(.rodata*) } > FLASH
    .data : { *(.data*) } > SRAM
    .bss : { *(.bss*) *(COMMON) } > SRAM
    ASSERT(SIZEOF(.data) == 0 && SIZEOF(.bss) == 0, "Reset routine has no RAM initializer")
}
