/* Frame renderer: "HH:MM" / "M:SS" in full display resolution and the pill
 * shaped progress frame. Pure computation, no hardware access: also built on
 * the host (tools/test_ui85.py compares it with the drawing, pixel by pixel).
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

#include "tables.h"

#ifndef X_SHIFT
#define X_SHIFT 0 /* moves the picture right (-5..5) to centre it in the window */
#endif
#define COLON_W 3
#define GAP 3
#define COLON_ROWS 0x1C /* rows 10..12 (page 1) and 18..20 (page 2) */
#define QUARTER (BAR_STEPS / 4)

uint8_t txt[5];
uint8_t hidden;
uint16_t bar_erased = BAR_STEPS;

static uint8_t x; /* column being produced */

/* Adds the frame pixels of column x. The table describes the upper right
 * quarter; positions run clockwise from 12 o'clock, 0..BAR_STEPS-1:
 * upper right q, lower right 399-q, lower left 400+q, upper left 799-q. */
static void frame(uint8_t *v)
{
    int8_t d = x - 64 - X_SHIFT;
    uint8_t c = d < 0 ? ~d : d; /* distance from the middle */
    uint8_t i, end, y;

    if (c >= BAR_COLS)
        return;
    i = pgm_read_byte(&bar_off[c]);
    end = pgm_read_byte(&bar_off[c + 1]);
    y = pgm_read_byte(&bar_top[c]);
    for (; i < end; i++, y++) {
        uint8_t q = pgm_read_byte(&bar_step[i]);
        uint16_t up = q, low = 2 * QUARTER - 1 - q;
        uint8_t bit = 1 << (y & 7);

        if (d < 0) {
            up = 4 * QUARTER - 1 - q;
            low = 2 * QUARTER + q;
        }
        if (up >= bar_erased)
            v[y >> 3] |= bit;
        y = 31 - y; /* mirror image in the lower half */
        if (low >= bar_erased)
            v[y >> 3] |= 1 << (y & 7);
        y = 31 - y;
    }
}

/* Emit one screen column: b0 = rows 5..7 and 24..25, see tables.h. */
static void col(uint8_t b0, uint8_t b1, uint8_t b2)
{
    uint8_t v[4];

    v[0] = b0 & 0xE0;
    v[1] = b1;
    v[2] = b2;
    v[3] = b0 & 0x03;
    if (bar_erased < BAR_STEPS)
        frame(v);
    for (uint8_t i = 0; i < 4; i++)
        oled_put(v[i]);
    x++;
}

void render_frame(void)
{
    uint8_t first = !txt[0]; /* a leading zero is not drawn */
    uint8_t width = 0, left;

    for (uint8_t i = first; i < 5; i++)
        width += (txt[i] == GLYPH_COLON ? COLON_W : DIGIT_W) + GAP;
    left = (128 + GAP - width) / 2 + X_SHIFT;

    x = 0;
    while (x < left)
        col(0, 0, 0);
    for (uint8_t i = first; i < 5; i++) {
        uint8_t g = txt[i];
        uint8_t colon = g == GLYPH_COLON;
        uint8_t show = !(hidden & (1 << i));
        const uint8_t *p = &font[g * (3 * DIGIT_W)];

        for (uint8_t n = colon ? COLON_W : DIGIT_W; n; n--) {
            if (!show)
                col(0, 0, 0);
            else if (colon)
                col(0, COLON_ROWS, COLON_ROWS);
            else
                col(pgm_read_byte(p), pgm_read_byte(p + 1), pgm_read_byte(p + 2));
            p += 3;
        }
        for (uint8_t n = GAP; n; n--)
            col(0, 0, 0);
    }
    while (x < 128)
        col(0, 0, 0);
}
