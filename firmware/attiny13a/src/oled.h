/* SSD1306 128x32 over bit-banged I2C, no frame buffer (64 B RAM only).
 *
 * The picture is computed on the fly and streamed column by column,
 * page by page. What is drawn is described by the globals below. */
#ifndef OLED_H
#define OLED_H

#include <stdint.h>

/* Variables are explicitly initialised before use: .noinit avoids the
 * startup code that zeroes .bss (saves flash). */
#ifdef __AVR__
#define NOINIT __attribute__((section(".noinit")))
#else
#define NOINIT
#endif

/* Glyph indices for txt[]: 0..9 = digits, GLYPH_COLON = ':' */
#define GLYPH_COLON 10

/* Text: 5 cells {m10, m1, ':', s10, s1} of glyph indices. A 0 in txt[0]
 * is not drawn (the 4 cells left are centered). */
extern uint8_t txt[5];

void oled_init(void); /* init + display on (charge pump on)         */
void oled_off(void);  /* display off + charge pump off (sleep)      */
void oled_draw(void); /* stream one whole frame (~35 ms)            */

/* Provided by oled.c (AVR) or by the host test harness. */
void oled_put(uint8_t b);

/* Provided by render.c: calls oled_put() 512 times. */
void render_frame(void);

#endif
