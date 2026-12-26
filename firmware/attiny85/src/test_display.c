/* Stage 4 test: OLED. Repeats:
 *   1. 2:00 with the complete frame, 8 s: check that the margin between the
 *      frame and the window is the same on every side
 *   2. all digits: 12:34, 56:78, 9:00, 2 s each
 *   3. the frame is erased clockwise from 12 o'clock
 *
 * Wrong picture?  Rebuild with  make X_SHIFT=2  (picture 2 px to the right,
 * -5..5), make OLED_FLIP=0  (upside down / mirrored),
 * make OLED_COM_CFG=0x12 (every other line missing),
 * make OLED_ADDR=0x3D (blank screen). */
#include <avr/io.h>
#include <util/delay.h>
#include "oled.h"

static void wait_ms(uint16_t n)
{
    while (n--)
        _delay_ms(1);
}

static void show(uint8_t a, uint8_t b, uint8_t c, uint8_t d, uint16_t ms)
{
    txt[0] = a;
    txt[1] = b;
    txt[2] = GLYPH_COLON;
    txt[3] = c;
    txt[4] = d;
    oled_draw();
    wait_ms(ms);
}

int main(void)
{
    DDRB = 1 << PB1;
    PORTB = 0;
    wait_ms(100); /* OLED power-up */
    oled_init();
    for (;;) {
        bar_erased = 0;
        show(0, 2, 0, 0, 8000);
        bar_erased = BAR_STEPS;
        show(1, 2, 3, 4, 2000);
        show(5, 6, 7, 8, 2000);
        show(0, 9, 0, 0, 2000);
        for (bar_erased = 0; bar_erased < BAR_STEPS; bar_erased += 3)
            show(0, 2, 0, 0, 10);
    }
}
