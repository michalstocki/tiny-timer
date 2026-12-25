/* Clock and timer, ATtiny85 @ 8 MHz (CKDIV8 off).
 *
 *   PB0 SDA   PB1 speaker (OC1A)   PB2 SCL   PB3 "run"   PB4 "+"/"-" (ADC2)
 *
 *   SET_HOUR -run-> SET_MIN -run-> CLOCK -run-> READY -run-> COUNT
 *   CLOCK: "+" and "-" together -> SET_HOUR
 *   READY: "+"/"-" change the time; 15 s without a press -> CLOCK
 *   COUNT: "run" -> READY (2:00); time is up -> SIGNAL -> CLOCK
 *   "run" held for 2 s: screen off (not while setting); "run": on again
 *
 * The time of day is counted in every state, also with the screen off. The
 * clock is dimmed after 30 s without a press. While counting down the time
 * is rounded down to whole seconds (1:59 comes at once, 0:00 stays for the
 * last second); the frame shows the exact remaining time. */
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
#define FIRST_HOUR 12 /* proposed at power-on: 12:00                      */
#define DEFAULT_MIN 2
#define MIN_MIN 1    /* settable time, minutes                            */
#define MAX_MIN 60
#define READY_TICKS (15 * TICKS_PER_SEC) /* unused timer -> clock         */
#define DIM_TICKS (30 * TICKS_PER_SEC)  /* unused clock is dimmed        */
/* Fine correction of the time, on top of OSCCAL: seconds the device loses in
 * 24 hours of real time (negative: it gains). */
#ifndef TIME_TRIM
#define TIME_TRIM 0
#endif
#if TIME_TRIM < -4000 || TIME_TRIM > 4000
#error "TIME_TRIM out of range: calibrate OSCCAL first"
#endif
/* OSCCAL_VAL: oscillator calibration found with the calib program. */

enum { SET_HOUR, SET_MIN, CLOCK, READY, COUNT, SIGNAL };
enum { FULL, DIM, OFF };         /* screen                                 */

static uint8_t state;
static uint8_t dirty;            /* the picture has to be drawn again      */
static uint8_t hour, min, sec, sub;  /* time of day; sub = ticks           */
static uint8_t set_h, set_m;     /* being set                              */
static uint8_t blink;            /* ticks, 0..124: visible, then hidden    */
static uint8_t left_m, left_s, left_sub; /* timer: time shown, ticks       */
static uint8_t off;              /* the screen is switched off             */
static uint16_t quiet;           /* ticks of the clock without a press     */
static uint16_t wait;            /* ticks to the next automatic change     */
static uint32_t total, acc;      /* timer length in ticks, frame remainder */

/* Final melody: C5 G4 C4 G4 (eighths), C5 (half note). At clk/64 the
 * periods 120, 160, 240 are exactly 3 : 4 : 6, so the intervals are pure;
 * the pitch is 8 cents flat. clk/16 is two octaves higher. */
#define EIGHTH_TICKS ((30000UL * TICKS_PER_SEC / TEMPO + 500) / 1000)
#define NOTE(n) (F_CPU / 200000 * (n) - 1) /* n = 3: C5, 4: G4, 6: C4 */
static const uint8_t melody[] PROGMEM = {
    NOTE(3), NOTE(4), NOTE(6), NOTE(4), NOTE(3)
};
static uint8_t note;             /* index of the next note                 */

static void next_note(void)
{
    if (note == sizeof melody) {
        tone_off();
        state = CLOCK;
        dirty = 1;
        return;
    }
    tone_on(pgm_read_byte(&melody[note]), MELODY_HIGH ? TONE_16 : TONE_64);
    note++;
    wait = note == sizeof melody ? 4 * EIGHTH_TICKS : EIGHTH_TICKS;
}

static void put(uint8_t i, uint8_t v) /* two digits */
{
    uint8_t t = 0;

    while (v >= 10) {
        v -= 10;
        t++;
    }
    txt[i] = t;
    txt[i + 1] = v;
}

static void draw(void)
{
    uint8_t a = left_m, b = left_s;

    hidden = 0;
    if (state == CLOCK) {
        a = hour;
        b = min;
        if (sec & 1)
            hidden = HIDE_COLON;
    } else if (state <= SET_MIN) {
        a = set_h;
        b = set_m;
        if (blink >= TICKS_PER_SEC / 2 + 1)
            hidden = state == SET_HOUR ? HIDE_LEFT : HIDE_RIGHT;
    }
    if (state <= CLOCK)
        bar_erased = BAR_STEPS;
    put(0, a);
    txt[2] = GLYPH_COLON;
    put(3, b);
    oled_draw();
}

static void enter_set(uint8_t h, uint8_t m)
{
    state = SET_HOUR;
    set_h = h;
    set_m = m;
    blink = 0;
}

static void enter_ready(void) /* 2:00, complete frame */
{
    state = READY;
    left_m = DEFAULT_MIN;
    left_s = 0;
    bar_erased = 0;
    wait = READY_TICKS;
}

static void count_second(void) /* one second less on the display */
{
    if (!left_s) {
        left_s = 60;
        left_m--;
    }
    left_s--;
}

static void tick(void) /* every 8 ms */
{
    if (++sub == TICKS_PER_SEC) {
        sub = 0;
        if (++sec == 60) {
            sec = 0;
            if (++min == 60) {
                min = 0;
                if (++hour == 24)
                    hour = 0;
            }
        }
        if (state == CLOCK)
            dirty = 1;
    }

    if (state != CLOCK)
        quiet = 0;
    else if (quiet < DIM_TICKS)
        quiet++;

    if (state <= SET_MIN) {
        if (++blink == TICKS_PER_SEC)
            blink = 0;
        if (blink == 0 || blink == TICKS_PER_SEC / 2 + 1)
            dirty = 1;
    } else if (state == READY) {
        if (!--wait) {
            state = CLOCK;
            dirty = 1;
        }
    } else if (state == COUNT) {
        /* the frame gets shorter by one pixel of its length (3 steps) every
         * total / (BAR_STEPS / 3) ticks */
        acc += BAR_STEPS / 3 + 1;
        if (acc >= total) {
            acc -= total;
            bar_erased += 3;
            dirty = 1;
        }
        if (++left_sub == TICKS_PER_SEC) {
            left_sub = 0;
            dirty = 1;
            if (left_m | left_s) {
                count_second();
            } else {
                state = SIGNAL;
                off = 0;                /* the signal is always shown     */
                bar_erased = BAR_STEPS;
                note = 0;
                next_note();
            }
        }
    } else if (state == SIGNAL) {
        if (!--wait)
            next_note();
    }
}

/* One hardware tick. The correction adds or leaves out a tick now and then:
 * a device losing D seconds a day makes 86400 - D of its own seconds in that
 * time and has to add D to them. */
static void trimmed_tick(void)
{
#if TIME_TRIM
    static uint32_t rest;

    rest += TIME_TRIM > 0 ? TIME_TRIM : -(TIME_TRIM);
    if (rest >= 86400UL - (TIME_TRIM)) {
        rest -= 86400UL - (TIME_TRIM);
        if (TIME_TRIM < 0)
            return;
        tick();
    }
#endif
    tick();
}

static uint8_t step(uint8_t e, uint8_t v, uint8_t n) /* 0..n-1, wraps */
{
    if (e == B_PLUS)
        return ++v == n ? 0 : v;
    return v ? v - 1 : n - 1;
}

static void button(uint8_t e)
{
    uint8_t pm = e == B_PLUS || e == B_MINUS;

    if (state == SIGNAL)
        return;
    if (off) {                          /* "run" only switches it on      */
        if (!pm)
            off = 0;
        return;
    }
    if (e == B_LONG) {
        if (state >= CLOCK) {
            off = 1;                    /* a running countdown goes on    */
            if (state == READY)
                state = CLOCK;
        }
        return;
    }
    dirty = 1;
    if (state <= SET_MIN) {
        blink = 0;                      /* show the change at once        */
        if (pm) {
            if (state == SET_HOUR)
                set_h = step(e, set_h, 24);
            else
                set_m = step(e, set_m, 60);
        } else if (state == SET_HOUR) {
            state = SET_MIN;
        } else {
            hour = set_h;
            min = set_m;
            sec = 0;
            sub = 0;
            state = CLOCK;
        }
    } else if (state == READY) {
        wait = READY_TICKS;
        if (e == B_PLUS) {
            if (left_m < MAX_MIN)
                left_m++;
        } else if (e == B_MINUS) {
            if (left_m > MIN_MIN)
                left_m--;
        } else {
            state = COUNT;
            total = (uint32_t)left_m * (60U * TICKS_PER_SEC);
            acc = 0;
            left_sub = 0;
            count_second();             /* show 1:59 at once              */
        }
    } else if (!pm) {
        enter_ready();                  /* from CLOCK, or COUNT stopped   */
    } else {
        dirty = 0;                      /* "+" / "-" do nothing here      */
    }
}

/* Brings the screen to the state it should have. */
static void update_screen(void)
{
    static uint8_t screen;              /* FULL after oled_init()         */
    uint8_t want = off ? OFF : quiet == DIM_TICKS ? DIM : FULL;

    if (want != screen) {
        if (want == OFF) {
            oled_off();
        } else if (screen == OFF) {
            draw();                     /* first, or the old picture shows */
            dirty = 0;
            oled_init();
        } else {
            oled_contrast(want == DIM ? DIM_CONTRAST : CONTRAST);
        }
        screen = want;
    }
}

int main(void)
{
#ifdef OSCCAL_VAL
    OSCCAL = OSCCAL_VAL;
#endif
    hw_init();
    delay_ms(100);                      /* OLED power-up                  */
    oled_init();
    enter_set(FIRST_HOUR, 0);
    dirty = 1;

    for (;;) {
        uint8_t e, b;

        while (next_tick())
            trimmed_tick();
        b = both;                       /* before the event: see ISR      */
        e = take_event();
        if (b | e)
            quiet = 0;                  /* any button: full brightness    */
        if (b) {
            both = 0;
            if (state == CLOCK && !off) {
                mute = 1;               /* until both are released        */
                e = 0;
                enter_set(hour, min);
                dirty = 1;
            }
        }
        if (e)
            button(e);
        update_screen();
        if (dirty && !off) {
            dirty = 0;
            draw();
        } else {
            idle();
        }
    }
}
