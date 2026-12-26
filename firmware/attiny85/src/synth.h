/* Small software synthesizer for the final melody (ATtiny85 @ 8 MHz).
 *
 * Timer1 makes an 8 bit PWM of 31.25 kHz (inaudible) on OC1A = PB1; every
 * second period its overflow interrupt computes a new sample (15625 Hz).
 * Timer0 is not used, so the time base is not disturbed.
 *
 * The sound is described by synth_patch.h, exported from
 * tools/synth/index.html. That page computes the same integers as this file;
 * tools/synth/test_synth.py compares the two and measures the CPU load. */
#ifndef SYNTH_H
#define SYNTH_H

#include <avr/interrupt.h>
#include <avr/io.h>
#include <avr/pgmspace.h>

/* inc: phase step per sample (65536 = one period), 0 = rest; len, gate: in
 * blocks of 16 samples (1.024 ms) */
struct synth_note { uint16_t inc1, inc2, len, gate; };

#include "synth_patch.h"

static volatile uint8_t synth_on; /* playing */
static uint8_t syn_out;           /* next PWM value                        */
static uint16_t syn_ph1, syn_ph2, syn_inc1, syn_inc2;
static uint16_t syn_env, syn_mod; /* volume and FM depth, 8.8              */
static uint16_t syn_left, syn_gate;
static uint8_t syn_div, syn_next, syn_attack;

/* a * b; the ATtiny85 has no multiplier. 42 cycles, whatever the numbers. */
static inline uint16_t mul8(uint8_t a, uint8_t b)
{
#ifdef __AVR__
    uint16_t r;
#define MUL_BIT(n) "clc\n\tsbrc %2," #n "\n\tadd %B0,%1\n\tror %B0\n\tror %A0\n\t"
    __asm__("clr %B0\n\t" MUL_BIT(0) MUL_BIT(1) MUL_BIT(2) MUL_BIT(3)
            MUL_BIT(4) MUL_BIT(5) MUL_BIT(6) MUL_BIT(7)
            : "=&r"(r) : "r"(a), "r"(b));
    return r;
#else
    return (uint16_t)(a * b);
#endif
}

/* Exponential decay, one block: rate 1 is about 1 s, 255 about 4 ms. */
static inline uint16_t syn_decay(uint16_t v, uint8_t rate)
{
    uint8_t h = v >> 8;

    return h ? v - (mul8(h, rate) >> 2) - 1 : 0;
}

static inline void syn_block(void) /* every 16 samples */
{
    uint8_t sustain = SYNTH_SUSTAIN;

    if (!syn_left) {
        const struct synth_note *n = &synth_notes[syn_next];

        if (syn_next == SYNTH_NOTES) {
            TIMSK &= ~(1 << TOIE1);
            TCCR1 = 0;      /* pin disconnected: PORTB1 = 0 */
            synth_on = 0;
            return;
        }
        syn_next++;
        syn_left = pgm_read_word(&n->len);
        syn_gate = pgm_read_word(&n->gate);
        if (syn_gate) {     /* else a rest: the last note fades out */
            syn_inc1 = pgm_read_word(&n->inc1);
            syn_inc2 = pgm_read_word(&n->inc2);
            syn_attack = 1;
            syn_mod = SYNTH_MOD << 8;
        }
    }
    syn_left--;
    if (syn_gate) {
        syn_gate--;
        if (syn_attack) {
            uint16_t e = syn_env + SYNTH_ATTACK;

            if (e < syn_env) {
                e = 0xFFFF;
                syn_attack = 0;
            }
            syn_env = e;
        } else if ((uint8_t)(syn_env >> 8) > sustain) {
            syn_env = syn_decay(syn_env, SYNTH_DECAY);
        }
    } else {
        syn_env = syn_decay(syn_env, SYNTH_RELEASE);
    }
}

#ifdef __AVR__
/* Every second overflow only flips a flag. In assembler, because the compiler
 * would save all the registers first; none of this changes SREG. */
ISR(TIMER1_OVF_vect, ISR_NAKED)
{
    __asm__("sbis %0, 0\n\trjmp 1f\n\tcbi %0, 0\n\trjmp __vector_synth\n"
            "1:\tsbi %0, 0\n\treti" :: "I"(_SFR_IO_ADDR(GPIOR0)));
}

void __vector_synth(void) __attribute__((signal, used, externally_visible));
#else /* host simulation: called for every sample */
extern "C" void __vector_synth(void);
#endif
void __vector_synth(void) /* one sample */
{
    uint8_t s;

    OCR1A = syn_out;        /* first, so that samples are evenly spaced */
    syn_ph1 += syn_inc1;
#if SYNTH_MODE == 2         /* FM: the 2nd oscillator bends the phase   */
    syn_ph2 += syn_inc2;
    s = pgm_read_byte(&synth_sine[syn_ph2 >> 8]);
    s = pgm_read_byte(&synth_wave[(uint8_t)((syn_ph1 >> 8) + (mul8(s, syn_mod >> 8) >> 8))]);
#elif SYNTH_MODE == 1       /* two oscillators, mixed                   */
    syn_ph2 += syn_inc2;
    s = (pgm_read_byte(&synth_wave[syn_ph1 >> 8]) >> 1) +
        (pgm_read_byte(&synth_wave[syn_ph2 >> 8]) >> 1);
#else
    s = pgm_read_byte(&synth_wave[syn_ph1 >> 8]);
#endif
    syn_out = mul8(s, syn_env >> 8) >> 8;
    if (!(++syn_div & 15)) {
        syn_div = 0;
        syn_block();
    }
#if SYNTH_MODE == 2         /* between two blocks, to spread the work   */
    else if (syn_div == 8 && (uint8_t)(syn_mod >> 8) > SYNTH_MOD_SUSTAIN)
        syn_mod = syn_decay(syn_mod, SYNTH_MOD_DECAY);
#endif
}

/* Starts the melody; synth_on goes to 0 at the end. */
static void synth_start(void)
{
    syn_ph1 = syn_ph2 = syn_env = syn_left = syn_gate = 0;
    syn_out = syn_next = 0;
    GPIOR0 = 0;
    syn_div = 15;           /* the first sample loads the first note */
    synth_on = 1;
    OCR1C = 255;
    OCR1A = 0;
    TCNT1 = 0;
    TCCR1 = (1 << PWM1A) | (1 << COM1A1) | (1 << CS10); /* clk/1 */
    TIMSK |= 1 << TOIE1;
}

#endif
