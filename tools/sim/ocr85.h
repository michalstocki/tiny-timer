// Reads the ATtiny85 picture: text rows 5..25 against the font in tables.h
// (tools/test_ui85.py checks the font itself), the rest is the frame.
#ifndef PROGMEM
#define PROGMEM
#endif
#include "tables.h"

static uint32_t column_bits(int x)
{
    uint32_t v = 0;
    for (int y = 5; y <= 25; y++) v |= (uint32_t)pixels[y][x] << y;
    return v;
}

// cell at column x0: digit, ':' or '_' (blank); 0 = something else
static char read_cell(int x0, bool colon)
{
    int w = colon ? 3 : DIGIT_W;
    bool blank = true, is_colon = colon;
    for (int c = 0; c < w; c++) {
        if (column_bits(x0 + c)) blank = false;
        if (column_bits(x0 + c) != 0x1C1C00u) is_colon = false;
    }
    if (blank) return '_';
    if (colon) return is_colon ? ':' : 0;
    for (int g = 0; g < 10; g++) {
        bool ok = true;
        for (int c = 0; c < w && ok; c++) {
            const uint8_t *p = &font[(g * DIGIT_W + c) * 3];
            uint32_t v = (p[0] & 0xE0u) | (uint32_t)p[1] << 8 | (uint32_t)p[2] << 16 | (uint32_t)(p[0] & 3) << 24;
            ok = column_bits(x0 + c) == v;
        }
        if (ok) return '0' + g;
    }
    return 0;
}

static std::string ocr(void)
{
    // colon position in the text: "12:34", "2:00", ":085" (calibration)
    for (int before = 2; before >= 0; before--) {
        int digits = before == 2 ? 4 : 3;
        int x = (128 - (digits * DIGIT_W + 3 + 3 * digits)) / 2;
        std::string s;
        bool ok = true;
        uint8_t used[128] = {0};
        for (int i = 0; i <= digits && ok; i++) {
            bool colon = i == before;
            char c = read_cell(x, colon);
            if (!c) ok = false;
            s += c;
            for (int k = 0; k < (colon ? 3 : DIGIT_W); k++) used[x + k] = 1;
            x += (colon ? 3 : DIGIT_W) + 3;
        }
        for (int c = 24; c < 104 && ok; c++)
            if (!used[c] && column_bits(c)) ok = false;
        if (ok && s.find_first_not_of('_') != std::string::npos) return s;
    }
    return "?";
}

static int bar_pixels(void)  // everything outside the text area
{
    int n = 0;
    for (int y = 0; y < 32; y++)
        for (int x = 0; x < 128; x++)
            if (pixels[y][x] && !(x >= 24 && x < 104 && y >= 5 && y <= 25)) n++;
    return n;
}
