/* Plays the sound of synth_patch.h (tools/synth/index.html) again and again,
 * 1.5 s apart. No display needed. */
#include <util/delay.h>
#include "synth.h"

int main(void)
{
    DDRB = 1 << PB1;
    PORTB = 0;
    sei();
    for (;;) {
        synth_start();
        while (synth_on)
            ;
        _delay_ms(1500);
    }
}
