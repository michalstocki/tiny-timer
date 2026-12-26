/* Shared time base and buttons (included by main.c and calib.c).
 *
 * Timer0 runs an 8 ms tick all the time (8 MHz / 256 / 250, exactly 125 ticks
 * per second). The ISR only counts ticks and decodes the buttons; the main
 * loop catches up with next_tick(), so drawing a frame never loses time (the
 * counter wraps after 2 s). Timer1 is left for the sound.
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
#define LONG_TICKS 250     /* x 8 ms = 2 s: long press of "run"           */

/* Button codes (raw readout and events). */
enum { B_NONE, B_RUN, B_PLUS, B_MINUS, B_LONG };

static volatile uint8_t ticks; /* free running 8 ms counter               */
static volatile uint8_t ev;    /* last button event                       */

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
        } else if (raw) {
            ev = raw;                   /* "+" / "-" act on press         */
        }
        repeat = REPEAT_DELAY - DEBOUNCE_TICKS;
        stable = raw;
    } else {               /* still the same                              */
        if (raw >= B_PLUS) {
            if (!--repeat) {
                repeat = REPEAT_TICKS;
                ev = raw;
            }
        } else if (raw == B_RUN && held && cnt == LONG_TICKS) {
            held = 0;
            ev = B_LONG;
        }
    }
}

EMPTY_INTERRUPT(PCINT0_vect) /* wake-up by "run" */

static void __attribute__((noinline)) delay_ms(uint16_t n)
{
    while (n--)
        _delay_ms(1);
}

/* Pins, ADC and tick timer; call once after reset / wake-up. */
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

/* Sleep in the given mode (MCUCR SM bits) until an interrupt; mode 0 = idle,
 * at most one 8 ms tick. */
static void snooze(uint8_t mode)
{
    MCUCR = mode | (1 << SE);
    CPU_SLEEP();
    MCUCR = 0;
}

/* Wait until "run" has been released for 30 ms in a row (contact bounce). */
static void __attribute__((unused)) wait_release(void)
{
    for (uint8_t n = 30; n; n--) {
        delay_ms(1);
        if (!(PINB & (1 << PB3)))
            n = 30 + 1; /* pressed: start again */
    }
}

#endif
