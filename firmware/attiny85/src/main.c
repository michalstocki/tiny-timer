/* Timer, ATtiny85 @ 8 MHz (CKDIV8 off).
 *
 *   PB0 SDA   PB1 speaker (OC1A)   PB2 SCL   PB3 "run"   PB4 "+"/"-" (ADC2)
 *
 *   READY -run-> COUNT -time is up-> SIGNAL -> READY (2:00)
 *   READY: "+"/"-" change the time; COUNT: "run" -> READY (2:00)
 *   "run" held for 2 s, or READY unused for 10 minutes: deep sleep; "run"
 *   wakes the device up (2:00)
 *
 * While counting down the time is rounded down to whole seconds (1:59 comes
 * at once, 0:00 stays for the last second); the frame shows the exact
 * remaining time. */
#include "oled.h"
#include "synth.h"
#include "timebase.h"

/* ---- settings (override on the make command line) ----------------------- */
#ifndef AUTO_SLEEP_MIN
#define AUTO_SLEEP_MIN 10 /* minutes without a press before deep sleep    */
#endif
#define DEFAULT_MIN 2
#define MIN_MIN 1    /* settable time, minutes                            */
#define MAX_MIN 60
#define SLEEP_TICKS ((uint32_t)(AUTO_SLEEP_MIN) * 60 * TICKS_PER_SEC)
/* OSCCAL_VAL: oscillator calibration found with the calib program.
 * The final melody: synth_patch.h. */

enum { READY, COUNT, SIGNAL };

static uint8_t state;
static uint8_t dirty;            /* the picture has to be drawn again      */
static uint8_t left_m, left_s, left_sub; /* time shown, ticks              */
static uint32_t total, acc;      /* timer length in ticks, frame remainder */
static uint32_t quiet;           /* ticks of READY without a press         */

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
    put(0, left_m);
    txt[2] = GLYPH_COLON;
    put(3, left_s);
    oled_draw();
}

static void enter_ready(void) /* 2:00, complete frame */
{
    state = READY;
    left_m = DEFAULT_MIN;
    left_s = 0;
    bar_erased = 0;
    quiet = 0;
    dirty = 1;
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
    if (state == READY) {
        quiet++;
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
                bar_erased = BAR_STEPS;
                synth_start();
            }
        }
    }
}

static void button(uint8_t e) /* not B_LONG */
{
    quiet = 0;
    if (state == READY) {
        dirty = 1;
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
    } else if (state == COUNT && e == B_RUN) {
        enter_ready();                  /* stopped                        */
    }
}

/* Display off, everything off, power-down until "run" is pressed. */
static void deep_sleep(void)
{
    oled_off();
    wait_release();
    TIMSK = 0;        /* no tick ISR while we wait for the wake-up press */
    ADCSRA = 0;       /* ADC off                                         */
    PCMSK = 1 << PCINT3;
    GIMSK = 1 << PCIE;
    snooze(1 << SM1); /* power-down                                      */
    GIMSK = 0;
    wait_release();   /* the wake-up press must not start the timer      */
}

int main(void)
{
#ifdef OSCCAL_VAL
    OSCCAL = OSCCAL_VAL;
#endif
    for (;;) {                          /* (re)start: power-on and wake-up */
        uint8_t e;

        hw_init();
        delay_ms(100);                  /* OLED power-up                  */
        oled_init();
        enter_ready();
        take_event();

        for (;;) {
            while (next_tick())
                tick();
            e = take_event();
            if (state == SIGNAL) {
                if (!synth_on)
                    enter_ready();
            } else if (e == B_LONG) {
                break;
            } else if (e) {
                button(e);
            }
            if (quiet >= SLEEP_TICKS)
                break;
            if (dirty) {
                dirty = 0;
                draw();
            } else {
                snooze(0);              /* until the next interrupt       */
            }
        }
        deep_sleep();
    }
}
