// Scenarios for the ATtiny85 version: clock, setting, timer.

static void level(double t_ms, int adc, int run = 1) { script.push_back({t_ms * 1000, run, adc}); }
enum { ADC_PLUS = 0, ADC_MINUS = 128, ADC_NONE = 255 };

// power-on 12:00 accepted with two presses; the clock runs from about 700 ms
static void accept_noon(void)
{
    press(300, RUN);
    press(600, RUN);
}
static const double T_NOON = 600 + 120 + 24;  // release + debounce

// shown at t, whatever the colon or a blinking group does at that moment
static std::string steady_at(double t_ms)
{
    std::string best = "(none)";
    for (auto &f : frames_of())
        if (f.first <= t_ms && f.second.find('_') == std::string::npos) best = f.second;
    return best;
}
static bool is_blinking(double from_ms, double to_ms, const char *hidden_text)
{
    for (auto &f : frames_of())
        if (f.first >= from_ms && f.first <= to_ms && f.second == hidden_text) return true;
    return false;
}
#define EXPECT(t, want, what) check(steady_at(t) == (want), "%s: %s (got %s)", what, want, steady_at(t).c_str())

static void check_frames_valid(void)
{
    int bad = 0;
    for (auto &f : frames_of())
        if (f.second == "?") bad++;
    check(bad == 0, "every frame decodes to a valid text (%d bad)", bad);
    common_checks();
}

static void scen85_first_set(void)
{
    printf("scenario: power-on asks for the time: hour, then minutes\n");
    reset_sim();
    press(2000, MINUS);           // 11
    press(2500, MINUS);           // 10
    press(3000, PLUS);            // 11
    press(5000, RUN);             // -> minutes
    press(7000, PLUS);            // 01
    press(7500, PLUS);            // 02
    press(9000, RUN);             // confirm: 11:02:00
    run_firmware(75);
    auto fr = frames_of();
    check(!fr.empty() && fr[0].second == "12:00" && fr[0].first < 1000, "first frame is 12:00 within 1 s (%s)", fr.empty() ? "" : fr[0].second.c_str());
    check(is_blinking(0, 2000, "__:00"), "the hour blinks");
    check(!is_blinking(0, 5000, "12:__") && !is_blinking(0, 5000, "11:__"), "the minutes do not blink yet");
    EXPECT(4900, "11:00", "- - +");
    check(is_blinking(5200, 7000, "11:__"), "after run the minutes blink");
    check(!is_blinking(5200, 9000, "__:00"), "and the hour does not");
    EXPECT(8900, "11:02", "+ +");
    // blink period: 1 s
    double a = 0, b = 0;
    for (auto &f : fr)
        if (f.second == "__:00") { if (!a) a = f.first; else if (!b) b = f.first; }
    check(fabs(b - a - 1000) < 60, "blinking period %.0f ms", b - a);
    // confirmed at t0: the minute changes 60 s later
    double t0 = 9000 + 120 + 24, t1 = 0;
    for (auto &f : fr)
        if (!t1 && f.second == "11:03") t1 = f.first;
    check(fabs(t1 - t0 - 60000) < 60, "seconds start at 0 when confirmed: 11:03 after %.2f s", (t1 - t0) / 1000);
    check_frames_valid();
}

static void scen85_wrap(void)
{
    printf("scenario: setting wraps around, holding repeats\n");
    reset_sim();
    double t = 300;
    for (int i = 0; i < 12; i++, t += 120) press(t, PLUS, 60);   // 12 -> 0
    double t_h0 = t;
    press(t + 500, MINUS);                                       // 23
    press(t + 1500, RUN);
    press(t + 2500, MINUS);                                      // 59
    press(t + 3500, PLUS);                                       // 00
    press(t + 4500, PLUS, 1500);                                 // repeats
    run_firmware(t / 1000 + 8);
    EXPECT(t_h0 + 400, "0:00", "23 -> 0");
    EXPECT(t_h0 + 1400, "23:00", "0 -> 23");
    EXPECT(t_h0 + 3400, "23:59", "minutes 0 -> 59");
    EXPECT(t_h0 + 4400, "23:00", "minutes 59 -> 0, the hour stays");
    int m = atoi(steady_at(t_h0 + 7500).c_str() + 3);
    check(m >= 11 && m <= 15, "holding + for 1.5 s makes %d steps", m);
    check_frames_valid();
}

static void scen85_clock(void)
{
    printf("scenario: clock, colon on for 1 s and off for 1 s, midnight\n");
    reset_sim();
    press(300, PLUS, 60);
    double t = 500;
    for (int i = 0; i < 10; i++, t += 120) press(t, PLUS, 60);   // 13 -> 23
    press(t, RUN, 60);
    press(t + 200, MINUS, 60);                                   // 59
    press(t + 400, RUN, 60);                                     // 23:59:00
    double t0 = t + 460 + 24;
    press(t0 + 5000, PLUS);                                      // alone: nothing
    press(t0 + 7000, MINUS);
    run_firmware(t0 / 1000 + 130);
    int bad = 0, n = 0;
    for (auto &f : frames_of()) {
        if (f.first < t0 + 20) continue;
        int s = (int)floor((f.first - t0 - 20) / 1000 + 0.05);   // seconds since confirmed
        int mins = (23 * 60 + 59 + s / 60) % 1440;
        char w[16];
        snprintf(w, sizeof w, "%d%c%02d", mins / 60, s % 2 ? '_' : ':', mins % 60);
        n++;
        if (f.second != w && bad++ < 5) printf("    %.0f ms: %s, expected %s\n", f.first, f.second.c_str(), w);
    }
    check(n >= 128 && n <= 132, "one frame per second (%d in 130 s), + and - alone do nothing", n);
    check(bad == 0, "23:59 -> 0:00 -> 0:01 with the blinking colon (%d wrong)", bad);
    int bar = 0;
    for (auto &e : evlog) if (e.kind == "frame" && e.bar) bar++;
    check(bar == 0, "no progress frame in the clock");
    check_frames_valid();
}

// "+" and "-" together, in every order of pressing and releasing
static void chord(double t, bool minus_first, bool minus_last, double gap, double hold)
{
    level(t, minus_first ? ADC_MINUS : ADC_PLUS);
    level(t + gap, ADC_PLUS);                       // both
    level(t + gap + hold, minus_last ? ADC_MINUS : ADC_PLUS);
    level(t + 2 * gap + hold, ADC_NONE);
}
static void scen85_chord(int order)
{
    bool mf = order & 1, ml = order & 2;
    printf("scenario: + and - together: %s first, %s released last\n", mf ? "-" : "+", ml ? "-" : "+");
    reset_sim();
    accept_noon();
    double t = 3000, hold = 2500;
    chord(t, mf, ml, 60, hold);
    press(8000, PLUS);            // 13
    press(9000, RUN);
    press(10000, RUN);
    run_firmware(14);
    double seen = 0;
    for (auto &f : frames_of())
        if (!seen && f.first > t && f.second == "__:00") seen = f.first;
    double limit = mf ? 700 : 2200;                 // "+" first: recognised by the 1.5 s hold
    check(seen && seen - t < limit, "the hour starts blinking after %.0f ms (limit %.0f)", seen - t, limit);
    EXPECT(7900, "12:00", "starts from the current time, the held buttons change nothing");
    EXPECT(8900, "13:00", "the next + works");
    EXPECT(13900, "13:00", "confirmed");
    check_frames_valid();
}
static void scen85_chord0(void) { scen85_chord(0); }
static void scen85_chord1(void) { scen85_chord(1); }
static void scen85_chord2(void) { scen85_chord(2); }
static void scen85_chord3(void) { scen85_chord(3); }

static void scen85_chord_short(void)
{
    printf("scenario: short + and - together; no false alarms\n");
    reset_sim();
    accept_noon();
    press(2000, PLUS, 1000);                        // alone, below 1.5 s
    press(4000, MINUS, 4000);                       // alone, long
    press(9000, PLUS, 100);                         // one after the other, released in between
    press(9200, MINUS, 100);
    chord(12000, true, false, 30, 100);             // "-" 30 ms before "+"
    run_firmware(15);
    check(!is_blinking(1000, 12000, "__:00"), "single presses do not open the setting");
    check(is_blinking(12000, 15000, "__:00"), "a 0.16 s press of both does");
    check_frames_valid();
}

static void scen85_reset_time(void)
{
    printf("scenario: setting keeps the current time and does not stop the clock\n");
    reset_sim();
    accept_noon();
    chord(63000, true, true, 60, 200);              // at 12:01
    press(66000, RUN);
    press(67000, PLUS);
    press(68000, RUN);                              // 12:02:00
    run_firmware(130);
    check(is_blinking(63000, 66000, "__:01"), "the blinking hour comes with the current minutes 12:01");
    double t1 = 0;
    for (auto &f : frames_of()) if (!t1 && f.second == "12:03") t1 = f.first;
    check(fabs(t1 - 68144 - 60000) < 60, "12:03 comes %.2f s after confirming 12:02", (t1 - 68144) / 1000);
    check_frames_valid();
}

static void check_melody(double t_expected)
{
    static const struct { const char *name; double hz, ms; } want[5] = {
        {"C5", 523.25, 152}, {"G4", 392.00, 152}, {"C4", 261.63, 152}, {"G4", 392.00, 152}, {"C5", 523.25, 608}};
    check(notes.size() == 5, "the signal has 5 notes (%zu)", notes.size());
    for (size_t k = 0; k < notes.size() && k < 5; k++) {
        double cents = 1200 * log2(notes[k].hz / want[k].hz);
        check(fabs(cents) < 10 && fabs(notes[k].ms - want[k].ms) < 20, "note %zu: %s %.1f Hz (%+.1f cents), %.0f ms",
              k + 1, want[k].name, notes[k].hz, cents, notes[k].ms);
    }
    if (!notes.empty())
        check(fabs(notes[0].t_ms - t_expected) < 25, "it starts %.0f ms from the exact moment", notes[0].t_ms - t_expected);
}

static void scen85_cycle(void)
{
    printf("scenario: clock -> timer 2:00 -> countdown -> signal -> clock\n");
    reset_sim();
    accept_noon();
    press(3000, RUN);                               // clock -> 2:00
    press(5000, RUN);                               // start
    press(20000, PLUS, 2000);                       // ignored
    press(30000, MINUS);
    double t0 = 5144;
    run_firmware(190);
    EXPECT(4900, "2:00", "run opens the timer");
    int n = 0, bad = 0, badbar = 0, redraws = 0, prev = 541;
    double maxgap = 0, last_t = 0, max_err = 0;
    bool full = false;
    for (auto &e : evlog) {
        if (e.kind != "frame") continue;
        double t = e.t / 1000;
        if (t > 3144 && t < 5100 && e.bar == 540) full = true;
        if (t < t0 || t >= t0 + 120000 - 5) continue;
        int left = 119 - (int)((t - t0 - 20) / 1000 + 0.03);
        char w[16];
        snprintf(w, sizeof w, "%d:%02d", left / 60, left % 60);
        n++;
        // near the change of a second either value is fine
        double phase = fmod(t - t0, 1000);
        if (e.text != w && phase > 60 && phase < 990 && bad++ < 5) printf("    %.0f ms: %s, expected %s\n", t, e.text.c_str(), w);
        double err = e.bar - 540 * (1 - (t - t0) / 120000);
        if (fabs(err) > fabs(max_err)) max_err = err;
        if (e.bar > prev) badbar++;
        if (e.bar != prev) { redraws++; if (last_t && t - last_t > maxgap) maxgap = t - last_t; last_t = t; }
        prev = e.bar;
    }
    check(full, "2:00 has the complete frame (540 px)");
    check(n > 300 && bad == 0, "1:59 .. 0:00 at the right moments (%d frames, %d wrong)", n, bad);
    check(badbar == 0 && fabs(max_err) < 8, "the frame only gets shorter, at most %.1f of 540 px from the exact length", max_err);
    check(redraws > 250 && maxgap < 1000, "it moves in %d steps, at most %.2f s apart", redraws, maxgap / 1000);
    check_melody(t0 + 120000);
    bool zero_ok = false, zero_bad = false;
    double t_clock = 0;
    for (auto &e : evlog) {
        double t = e.t / 1000;
        if (e.kind != "frame" || t < t0 + 120000 + 5) continue;
        if (!t_clock && e.text == "0:00") { zero_ok = true; if (e.bar) zero_bad = true; }
        else if (!t_clock) t_clock = t;
    }
    check(zero_ok && !zero_bad, "0:00 with an empty frame during the signal");
    check(fabs(t_clock - t0 - 120000 - 1216) < 60, "then the clock returns after %.2f s", (t_clock - t0 - 120000) / 1000);
    // the clock was set to 12:00:00 at T_NOON: 12:03 is due 180 s later
    double t3 = 0;
    for (auto &f : frames_of()) if (!t3 && f.second == "12:03") t3 = f.first;
    check(fabs(t3 - T_NOON - 180000) < 60, "the clock lost nothing meanwhile: 12:03 after %.2f s", (t3 - T_NOON) / 1000);
    check_frames_valid();
}

static void scen85_ready(void)
{
    printf("scenario: setting the timer 1:00 .. 60:00, back to the clock after 15 s\n");
    reset_sim();
    accept_noon();
    press(2000, RUN);
    press(3000, PLUS);            // 3:00
    press(4000, MINUS, 1500);     // down to 1:00
    press(7000, PLUS, 6500);      // up to 60:00
    run_firmware(35);
    EXPECT(3900, "3:00", "+");
    EXPECT(6900, "1:00", "- stops at 1:00");
    EXPECT(13400, "60:00", "+ stops at 60:00");
    double back = 0;
    for (auto &f : frames_of()) if (!back && f.first > 14000 && f.second.substr(0, 2) == "12") back = f.first;
    check(back > 13500 + 14900 && back < 13500 + 15200, "the clock returns %.2f s after the last press", (back - 13500) / 1000);
    check(notes.empty(), "no signal");
    check_frames_valid();
}

static void scen85_stop(void)
{
    printf("scenario: run stops the countdown (2:00), then the clock returns; long press does nothing\n");
    reset_sim();
    accept_noon();
    press(2000, RUN);
    press(2500, PLUS);            // 3:00
    press(3000, RUN);             // start
    press(8000, RUN);             // stop
    press(30000, RUN, 3000);      // long press in the clock
    run_firmware(40);
    EXPECT(7900, "2:55", "counting");
    EXPECT(8500, "2:00", "stopped");
    EXPECT(22500, "2:00", "waiting");
    EXPECT(23500, "12:00", "clock after 15 s");
    EXPECT(39000, "12:00", "still the clock after the long press");
    check(sleeping_pd == 0, "never in power-down: the clock would stop");
    check(notes.empty(), "no signal");
    check_frames_valid();
}

static void scen85_hour(void)
{
    printf("scenario: 60:00 countdown\n");
    reset_sim();
    accept_noon();
    press(2000, RUN);
    press(3000, PLUS, 6500);
    press(10000, RUN);
    run_firmware(3700);
    double t0 = 10144;
    int prev = 541, up = 0;
    for (auto &e : evlog) {
        if (e.kind != "frame" || e.t / 1000 < t0 || e.t / 1000 > t0 + 3599900) continue;
        if (e.bar > prev) up++;
        prev = e.bar;
    }
    EXPECT(11000, "59:59", "60:00 starts with 59:59");
    check(up == 0 && prev <= 4, "the frame shrinks to %d px just before the end", prev);
    check_melody(t0 + 3600000);
    check(steady_at(3690000).substr(0, 3) == "13:", "clock 13:.. afterwards (got %s)", steady_at(3690000).c_str());
    check_frames_valid();
}

#define SCENARIOS_85 \
    {"first_set", scen85_first_set}, {"wrap", scen85_wrap}, {"clock", scen85_clock}, \
    {"chord0", scen85_chord0}, {"chord1", scen85_chord1}, {"chord2", scen85_chord2}, {"chord3", scen85_chord3}, \
    {"chord_short", scen85_chord_short}, {"reset_time", scen85_reset_time}, {"cycle", scen85_cycle}, \
    {"ready", scen85_ready}, {"stop", scen85_stop}, {"hour", scen85_hour}
