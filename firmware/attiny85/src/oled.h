/* SSD1306 128x32 over bit-banged I2C, no frame buffer (it would take
 * all 512 B of RAM).
 *
 * The picture is computed on the fly and streamed column by column,
 * page by page. What is drawn is described by the globals below. */
#ifndef OLED_H
#define OLED_H

#include <stdint.h>

/* Glyph indices for txt[]: 0..9 = digits, GLYPH_COLON = ':' */
#define GLYPH_COLON 10

/* Text: 5 cells of glyph indices, e.g. {h10, h1, ':', m10, m1}. A 0 in
 * txt[0] is not drawn (the 4 cells left are centered). */
extern uint8_t txt[5];
/* Bit i set: cell i is left blank (blinking), the others do not move. */
extern uint8_t hidden;
#define HIDE_LEFT 0x03  /* txt[0], txt[1] */
#define HIDE_COLON 0x04
#define HIDE_RIGHT 0x18 /* txt[3], txt[4] */

/* Progress frame: 0 = complete, BAR_STEPS = not drawn. It is erased
 * clockwise from 12 o'clock; 3 steps are 1 pixel of its length. */
#define BAR_STEPS 800
extern uint16_t bar_erased;

/* Brightness (contrast register, 0..255). */
#ifndef CONTRAST
#define CONTRAST 0x7F     /* full: the reset value of the SSD1306       */
#endif
#ifndef DIM_CONTRAST
#define DIM_CONTRAST 0x01 /* unused clock                               */
#endif

void oled_init(void); /* init + display on, full brightness         */
void oled_contrast(uint8_t v);
void oled_off(void);  /* display off + charge pump off (sleep)      */
void oled_draw(void); /* stream one whole frame                     */

/* Provided by oled.c (AVR) or by the host test harness. */
void oled_put(uint8_t b);

/* Provided by render.c: calls oled_put() 512 times. */
void render_frame(void);

#endif
