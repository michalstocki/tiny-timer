/* Tiny timer, ATtiny13A @ 9.6 MHz (CKDIV8 off).
 *
 *   PB0 SDA   PB1 speaker (OC0B)   PB2 SCL   PB3 "run"   PB4 "+"/"-" (ADC2)
 *
 * States: ready (M:SS, "+"/"-" change it) -> counting down -> signal -> ready
 * at 2:00; a long press of "run" puts the device to deep sleep.
 * The display shows the remaining time rounded down to whole seconds: the
 * first frame after the start is 1:59, and 0:00 stays for the last second.
 * While the signal plays Timer0 is switched to tone generation on OC0B. */
#define AUTO_REPEAT 1 /* holding "+" / "-" keeps changing the time */
#include <avr/pgmspace.h>
#include "oled.h"
#include "timebase.h"

/* ---- settings (override on the make command line) ----------------------- */
#ifndef TEMPO
#define TEMPO 200    /* of the final melody, quarter notes per minute     */
#endif
#ifndef MELODY_HIGH
#define MELODY_HIGH 0 /* 1 = two octaves higher (louder on small speakers) */
#endif
#define DEFAULT_MIN 2
#define MIN_MIN 1    /* lowest settable time, minutes (1:00); max is 60:00 */
/* OSCCAL_VAL: oscillator calibration found with the calib program. */

#if FEATURE_BAR
NOINIT static uint16_t total;   /* set time in seconds                     */
NOINIT static int16_t q, r;     /* progress bar: bar_lit = q + 1           */
#endif

/* Decrement the decimal number whose last digit is txt[i]; digits are
 * m10 m1 : s10 s1 (indices 0 1 . 3 4), seconds roll over at 59. */
static void dec(uint8_t i)
{
    while (!txt[i]) {
        txt[i] = (i == 3) ? 5 : 9;
        i = (i == 3) ? 1 : i - 1;
    }
    txt[i]--;
}

static void ready(void) /* 2:00, full frame, waiting for "run" */
{
    running = 0;
    txt[0] = 0;
    txt[1] = DEFAULT_MIN;
    txt[2] = GLYPH_COLON;
    txt[3] = 0;
    txt[4] = 0;
#if FEATURE_BAR
    bar_lit = BAR_PIXELS;
#endif
    oled_draw();
}

/* Final melody: C5 G4 C4 G4 (eighths), C5 (half note). Timer0 periods at
 * clk/256, f = F_CPU / 512 / period: 36, 48, 72 at 9.6 MHz (30, 40, 60 at
 * 8 MHz) are exactly 3 : 4 : 6, so the intervals are pure; the pitch is
 * 8 cents flat. clk/64 gives the same melody two octaves higher. */
#define EIGHTH_MS (30000 / TEMPO)
#define NOTE(n) (F_CPU / 800000 * (n) - 1) /* n = 3: C5, 4: G4, 6: C4 */
static const uint8_t melody[] PROGMEM = {
    NOTE(3), NOTE(4), NOTE(6), NOTE(4), NOTE(3)
};

static void play(void)
{
    const uint8_t *p = melody;

    TIMSK0 = 0;
    TCCR0B = MELODY_HIGH ? CS_TONE : 1 << CS02;
    TCCR0A = (1 << COM0B0) | (1 << WGM01); /* toggle OC0B on compare (OCR0B=0) */
    do {
        OCR0A = pgm_read_byte(p++);
        TCNT0 = 0;
        delay_ms(EIGHTH_MS);
    } while (p != melody + sizeof melody);
    delay_ms(3 * EIGHTH_MS); /* the last note is 4 eighths long */
    timer_tick(); /* also disconnects OC0B: the pin falls back to PORTB1 = 0 */
}

/* Display off, everything off, power-down until "run" is pressed. */
static void sleep_now(void)
{
    oled_off();
    wait_release();
    TIMSK0 = 0;       /* no tick ISR while we wait for the wake-up press */
    ADCSRA = 0;       /* ADC off                                         */
    PCMSK = 1 << PCINT3;
    GIMSK = 1 << PCIE;
    snooze(1 << SM1); /* power-down */
    GIMSK = 0;
    wait_release();   /* the wake-up press must not start the timer */
}

int main(void)
{
    uint8_t e;
    uint8_t *t = txt;

    /* Keep the address of txt in the Y register: t[i] takes 2 bytes of flash
     * where txt[i] takes 4. The empty asm hides that t == txt. */
    BASE_POINTER(t);

#ifdef OSCCAL_VAL
    OSCCAL = OSCCAL_VAL;
#endif
    for (;;) {                          /* (re)start: power-on and wake-up */
        hw_init();
        delay_ms(100);                  /* OLED power-up                   */
        oled_init();
        ready();
        ev = 0;

        for (;;) {
            wait_event();
            e = ev;
            ev = 0;
#ifdef AUTO_SLEEP_S
            mark = secs;
#endif

            if (e == B_LONG) {
                break;
            } else if (e == B_RUN) {
                if (running) {
                    ready();            /* stop (not pause) -> 2:00        */
                } else {
                    running = 1;
#if FEATURE_BAR
                    {
                        uint8_t m = (t[0] << 3) + (t[0] << 1) + t[1];
                        total = (m << 6) - (m << 2);   /* minutes * 60 */
                    }
                    q = BAR_PIXELS - 1;
                    r = total - 1;
#endif
                    cli();              /* first second starts now         */
                    TCNT0 = 0;
                    tick = 0;
                    seen = secs;
                    sei();
                    goto next_second;   /* show 1:59 at once               */
                }
            } else if (e) {             /* "+" or "-", only when not running */
                if (!running) {
                    if (e == B_PLUS) {
                        if (t[0] < 6) {
                            if (++t[1] == 10) {
                                t[1] = 0;
                                t[0]++;
                            }
                        }
                    } else if (t[0] || t[1] > MIN_MIN) {
                        dec(1);
                    }
                    oled_draw();
                }
            } else {                    /* one more second elapsed         */
                seen++;
                if (t[0] | t[1] | t[3] | t[4]) {
next_second:
                    dec(4);
#if FEATURE_BAR
                    r -= BAR_PIXELS;
                    while (r < 0) {
                        r += total;
                        q--;
                    }
                    bar_lit = q + 1;
#endif
                    oled_draw();
                } else {                /* 0:00 is over: signal            */
#if FEATURE_BELL
                    bell = 1;
                    oled_draw();
#endif
                    play();
#if FEATURE_BELL
                    bell = 0;
#endif
                    ready();
                    ev = 0;
                }
            }
        }

        sleep_now();
    }
}
