/* Shared time base, buttons and tone (included by main.c and calib.c).
 *
 * Timer0 runs an 8 ms tick all the time (8 MHz / 256 / 250, exactly 125 ticks
 * per second). The ISR only counts ticks and decodes the buttons; the main
 * loop catches up with next_tick(), so drawing a frame never loses time (the
 * counter wraps after 2 s). Timer1 makes the tone, independently of Timer0.
 *   "run"   PB3 to GND (internal pull-up)
 *   "+"/"-" PB4 = ADC2, resistor ladder, free running 8 bit ADC */
#ifndef TIMEBASE_H
#define TIMEBASE_H

#include <avr/io.h>
#include <avr/interrupt.h>
#include <util/delay.h>

#ifdef __AVR__
#define CPU_SLEEP() __asm__ volatile("sei\n\tsleep" ::: "memory")
#else /* host simulation (tools/sim) */
extern "C" void sim_sleep(void);
#define CPU_SLEEP() sim_sleep()
#endif

#define TICKS_PER_SEC 125
#define DEBOUNCE_TICKS 3   /* x 8 ms = 24 ms                              */
#define REPEAT_DELAY 63    /* x 8 ms = 0.5 s: hold time before repeating  */
#define REPEAT_TICKS 10    /* x 8 ms = 80 ms: one step                    */
#define HOLD_TICKS 188     /* x 8 ms = 1.5 s: "+" held, see "both" below  */
#define LONG_TICKS 250     /* x 8 ms = 2 s: long press of "run"           */

/* Button codes (raw readout and events). */
enum { B_NONE, B_RUN, B_PLUS, B_MINUS, B_LONG };

static volatile uint8_t ticks; /* free running 8 ms counter               */
static volatile uint8_t ev;    /* last button event                       */
/* "+" and "-" together. "+" shorts PB4 to GND, so together they read like
 * "+" alone. Set when the code goes from one to the other without a release
 * in between, or when "+" (perhaps with "-" hiding behind it) is held. */
static volatile uint8_t both;
/* Set by the main loop: ignore "+" / "-" until they are released. */
static volatile uint8_t mute;

ISR(TIMER0_COMPA_vect)
{
    static uint8_t last;   /* raw code of the previous tick               */
    static uint8_t cnt;    /* ticks it has been stable                    */
    static uint8_t stable; /* last debounced code                         */
    static uint8_t held;   /* "run" is pressed                            */
    static uint8_t repeat; /* ticks to the next repeated event            */
    uint8_t raw = B_RUN, v = ADCH; /* left adjusted: 0..255 = 0..VCC      */

    ticks++;
    if (PINB & (1 << PB3))
        raw = v < 64 ? B_PLUS : v < 192 ? B_MINUS : B_NONE;

    if (raw != last) {
        last = raw;
        cnt = 0;
        return;
    }
    if (cnt <= LONG_TICKS)
        cnt++;             /* stops at LONG_TICKS + 1                     */
    if (cnt < DEBOUNCE_TICKS)
        return;

    if (raw != stable) {   /* debounced change                            */
        if (raw == B_RUN) {
            held = 1;                   /* "run" acts on release          */
        } else if (held) {
            held = 0;
            ev = B_RUN;
        } else if (raw && !mute) {
            ev = raw;                   /* "+" / "-" act on press         */
            if (stable >= B_PLUS && stable != raw)
                both = 1;
        }
        repeat = REPEAT_DELAY - DEBOUNCE_TICKS;
        stable = raw;
    } else {               /* still the same                              */
        if (raw == B_NONE)
            mute = 0;
        if (raw >= B_PLUS && !mute) {
            if (!--repeat) {
                repeat = REPEAT_TICKS;
                ev = raw;
            }
            if (raw == B_PLUS && cnt == HOLD_TICKS)
                both = 1;
        } else if (raw == B_RUN && held && cnt == LONG_TICKS) {
            held = 0;
            ev = B_LONG;
        }
    }
}

static void __attribute__((noinline)) delay_ms(uint16_t n)
{
    while (n--)
        _delay_ms(1);
}

/* Pins, ADC and tick timer; call once after reset. */
static void hw_init(void)
{
    DDRB = 1 << PB1;                /* speaker pin low output; SDA/SCL released */
    PORTB = 1 << PB3;               /* pull-up on "run"                */
    ADMUX = (1 << ADLAR) | 2;       /* ADC2, VCC reference, 8 bit      */
    ADCSRA = (1 << ADEN) | (1 << ADSC) | (1 << ADATE) | 7; /* free running, /128 */
    TCCR0A = 1 << WGM01;            /* CTC                             */
    OCR0A = 250 - 1;
    TCCR0B = 1 << CS02;             /* clk/256                         */
    TIMSK = 1 << OCIE0A;
    sei();
}

/* 1 = one more tick has passed since the last call that returned 1. */
static uint8_t next_tick(void)
{
    static uint8_t done;

    if (done == ticks)
        return 0;
    done++;
    return 1;
}

/* Takes the last button event. */
static uint8_t take_event(void)
{
    uint8_t e;

    cli();
    e = ev;
    ev = 0;
    sei();
    return e;
}

/* Idle until the next interrupt (at most one 8 ms tick). */
static void idle(void)
{
    MCUCR = 1 << SE;
    CPU_SLEEP();
    MCUCR = 0;
}

/* Tone on OC1A (PB1): Timer1 is cleared by OCR1C and toggles the pin once per
 * period, f = F_CPU / 2 / prescaler / (top + 1). */
#define TONE_64 ((1 << CS12) | (1 << CS11) | (1 << CS10)) /* clk/64 */
#define TONE_16 ((1 << CS12) | (1 << CS10))               /* clk/16 */
#define TONE_TOP(hz) ((uint8_t)((F_CPU / 128 + (hz) / 2) / (hz) - 1)) /* at clk/64 */

static void tone_on(uint8_t top, uint8_t prescaler)
{
    OCR1A = 0;
    OCR1C = top;
    TCNT1 = 0;
    TCCR1 = (1 << CTC1) | (1 << COM1A0) | prescaler;
}

static void tone_off(void)
{
    TCCR1 = 0; /* OC1A disconnected: the pin falls back to PORTB1 = 0 */
}

#endif
