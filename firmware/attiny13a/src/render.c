/* Frame renderer: "M:SS" (5x7 font scaled x3).
 * Pure computation, no hardware access: also built on the host
 * (tools/host_render.c) to check the picture without a display.
 *
 * The OLED is in VERTICAL addressing mode, so the stream is column by
 * column: 4 bytes (pages 0..3 = rows 0..31, bit0 = top) for x = 0..127. */
#include "oled.h"

#ifdef __AVR__
#include <avr/pgmspace.h>
#else
#define PROGMEM
#define pgm_read_byte(a) (*(const uint8_t *)(a))
#endif

NOINIT uint8_t txt[5];

/* 5x7 font, glyph = 5 columns, bit0 = top row. 0-9 and ':'. */
static const uint8_t font[11 * 5] PROGMEM = {
    0x3E, 0x51, 0x49, 0x45, 0x3E, /* 0 */
    0x00, 0x42, 0x7F, 0x40, 0x00, /* 1 */
    0x42, 0x61, 0x51, 0x49, 0x46, /* 2 */
    0x21, 0x41, 0x45, 0x4B, 0x31, /* 3 */
    0x18, 0x14, 0x12, 0x7F, 0x10, /* 4 */
    0x27, 0x45, 0x45, 0x45, 0x39, /* 5 */
    0x3C, 0x4A, 0x49, 0x49, 0x30, /* 6 */
    0x01, 0x71, 0x09, 0x05, 0x03, /* 7 */
    0x36, 0x49, 0x49, 0x49, 0x36, /* 8 */
    0x06, 0x49, 0x49, 0x29, 0x1E, /* 9 */
    0x00, 0x00, 0x14, 0x00, 0x00, /* : */
};


/* Column being produced. Lives in a register (build with -ffixed-r11), like
 * the hot variables in timebase.h: saves flash on every access. */
#ifdef __AVR__
register uint8_t x asm("r11");
#else
static uint8_t x;
#endif

/* Emit one screen column. f = 7 font rows (bit0 = top). Every font row
 * becomes 3 screen rows: font row k -> rows 5+3k .. 7+3k (text is 21 px
 * tall in rows 5..25). */
static void col(uint8_t f)
{
    uint32_t v = 0;
    uint32_t m = 7UL << 5;

    for (uint8_t i = 7; i; i--) {
        if (f & 1)
            v |= m;
        f >>= 1;
        m <<= 3;
    }
    oled_put(v);
    oled_put(v >> 8);
    oled_put(v >> 16);
    oled_put(v >> 24);
    x++;
}

/* txt[] = {m10, m1, ':', s10, s1}; a zero in txt[0] is not drawn and the
 * remaining 4 cells (18 px each) are centered. */
void render_frame(void)
{
    uint8_t ci = !txt[0];            /* first cell drawn                   */
    uint8_t left = ci ? 28 : 19;     /* uint8_t throughout: smaller code   */

    x = 0;
    while (x < left)
        col(0);
    for (; ci < 5; ci++) {
        uint8_t g = txt[ci];
        const uint8_t *p = &font[(uint8_t)((g << 2) + g)];
        for (uint8_t fc = 6; fc; fc--) {
            uint8_t f = 0;           /* 6th column is the gap              */
            if (fc != 1)
                f = pgm_read_byte(p++);
            col(f);
            col(f);
            col(f);
        }
    }
    while (x < 128)
        col(0);
}
