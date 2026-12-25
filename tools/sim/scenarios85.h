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
    printf("scenario: run stops the countdown (2:00), then the clock returns\n");
    reset_sim();
    accept_noon();
    press(2000, RUN);
    press(2500, PLUS);            // 3:00
    press(3000, RUN);             // start
    press(8000, RUN);             // stop
    run_firmware(40);
    EXPECT(7900, "2:55", "counting");
    EXPECT(8500, "2:00", "stopped");
    EXPECT(22500, "2:00", "waiting");
    EXPECT(23500, "12:00", "clock after 15 s");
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

// brightness at t: FULL_B, DIM_B or -1 (off)
enum { FULL_B = 0x7F, DIM_B = 0x01, OFF_B = -1 };
static int screen_at(double t_ms)
{
    int l = OFF_B;
    for (auto &s : screen_log) if (s.t_ms <= t_ms) l = s.level;
    return l;
}
static double screen_change(double from_ms, int level)  // first change to level
{
    for (auto &s : screen_log) if (s.t_ms >= from_ms && s.level == level) return s.t_ms;
    return -1;
}
static int frames_between(double a, double b)
{
    int n = 0;
    for (auto &f : frames_of()) if (f.first >= a && f.first <= b) n++;
    return n;
}
#define SCREEN(t, want, what) check(screen_at(t) == (want), "%s (brightness %d)", what, screen_at(t))

static void scen85_dim(void)
{
    printf("scenario: the unused clock is dimmed after 30 s, any button restores it\n");
    reset_sim();
    press(40000, RUN);                              // setting: never dimmed
    press(41000, RUN);                              // clock from 41144
    press(80000, PLUS);
    press(115000, MINUS);
    chord(155000, true, true, 60, 300);
    press(158000, RUN);
    press(159000, RUN);                             // clock from 159144
    press(195000, RUN);                             // dimmed -> timer at once
    press(196000, RUN);                             // countdown to 316144
    run_firmware(355);
    SCREEN(39900, FULL_B, "full while setting the time");
    double d = screen_change(41000, DIM_B);
    check(fabs(d - 41144 - 30000) < 60, "dimmed %.2f s after the last press", (d - 41144) / 1000);
    double f = screen_change(80000, FULL_B);
    check(f > 0 && f - 80000 < 60, "+ restores it after %.0f ms", f - 80000);
    d = screen_change(80000, DIM_B);
    check(fabs(d - 80000 - 30000) < 100, "dimmed again %.2f s later", (d - 80000) / 1000);
    f = screen_change(115000, FULL_B);
    check(f > 0 && f - 115000 < 60, "- restores it too, after %.0f ms", f - 115000);
    SCREEN(154900, DIM_B, "dimmed before + and -");
    check(is_blinking(155000, 158000, "__:01"), "+ and - together still open the setting");
    SCREEN(157900, FULL_B, "at full brightness");
    SCREEN(194900, DIM_B, "dimmed before run");
    EXPECT(195900, "2:00", "run opens the timer at once");
    bool full = true;
    for (auto &s : screen_log) if (s.t_ms > 195200 && s.t_ms < 317000 && s.level != FULL_B) full = false;
    check(full && screen_at(196000) == FULL_B, "full during the countdown and the signal");
    d = screen_change(200000, DIM_B);
    check(fabs(d - 316144 - 1216 - 30000) < 100, "dimmed %.2f s after the signal", (d - 316144 - 1216) / 1000);
    check(screen_log.size() == 10, "nothing else changed the brightness (%zu changes)", screen_log.size());
    check_frames_valid();
}

static void scen85_off(void)
{
    printf("scenario: run held for 2 s switches the screen off, the clock goes on\n");
    reset_sim();
    press(300, RUN, 3000);                          // ignored: the time is not set
    press(5000, RUN);
    press(6000, RUN);                               // 12:00:00 at 6144
    press(10000, RUN, 3000);                        // off at 12 s
    press(20000, PLUS, 3000);                       // nothing
    chord(25000, true, true, 60, 2000);             // nothing
    press(100000, RUN);                             // on, still the clock
    press(105000, RUN);                             // timer 2:00
    press(107000, RUN, 2500);                       // off from there as well
    press(130000, RUN);
    press(170000, RUN, 2500);                       // off from the dimmed clock
    press(180000, RUN, 2500);                       // a long press switches it on
    run_firmware(190);
    SCREEN(4900, FULL_B, "no switching off while setting");
    EXPECT(4900, "12:00", "still setting the hour");
    double d = screen_change(9000, OFF_B);
    check(d > 11900 && d < 12100, "off %.2f s after pressing", (d - 10000) / 1000);
    check(frames_between(12100, 100000) == 0, "nothing is drawn while it is off (%d frames)", frames_between(12100, 100000));
    SCREEN(99900, OFF_B, "+, - and both together do not switch it on");
    d = screen_change(20000, FULL_B);
    check(d > 100000 && d < 100250, "run switches it on, %.0f ms after pressing", d - 100000);
    double fr = 0;
    for (auto &f : frames_of()) if (!fr && f.first > 90000) fr = f.first;
    check(fr && fr < d, "the new picture is sent before the screen lights up");
    EXPECT(d + 1, "12:01", "with the right time");
    EXPECT(104900, "12:01", "and does not open the timer");
    EXPECT(106900, "2:00", "the next run does");
    SCREEN(129000, OFF_B, "off from the timer");
    EXPECT(131500, "12:02", "then on with the clock");
    SCREEN(169000, DIM_B, "dimmed");
    SCREEN(175000, OFF_B, "off from the dimmed clock");
    SCREEN(183000, FULL_B, "on by a long press, and stays on");
    double t3 = 0;
    for (auto &f : frames_of()) if (!t3 && f.first > 183000 && f.second == "12:03") t3 = f.first;
    check(fabs(t3 - 6144 - 180000) < 60, "12:03 comes %.2f s after 12:00: no time lost", (t3 - 6144) / 1000);
    check(sleeping_pd == 0, "never in power-down: the clock would stop");
    check_frames_valid();
}

static void scen85_off_count(void)
{
    printf("scenario: screen off during the countdown\n");
    reset_sim();
    accept_noon();
    press(2000, RUN);
    press(3000, RUN);                               // 2:00 from 3144
    press(10000, RUN, 2500);                        // off, counting goes on
    press(30000, RUN);                              // on, still counting
    press(40000, RUN, 2500);                        // off again
    run_firmware(160);
    SCREEN(29000, OFF_B, "off");
    SCREEN(31000, FULL_B, "on");
    EXPECT(31500, "1:31", "the countdown went on");
    SCREEN(122000, OFF_B, "off again");
    check(screen_at(123300) == FULL_B, "the signal switches the screen on");
    EXPECT(123700, "0:00", "during the signal");
    check_melody(3144 + 120000);
    EXPECT(126000, "12:02", "then the clock");
    SCREEN(150000, FULL_B, "at full brightness");
    SCREEN(155500, DIM_B, "dimmed after 30 s");
    check_frames_valid();
}

#ifdef TIME_TRIM
// One day on an ideal oscillator: a device corrected for losing TIME_TRIM
// seconds a day has to be ahead by 86400 / (86400 - TIME_TRIM).
static void scen85_trim(void)
{
    printf("scenario: one day with TIME_TRIM=%d\n", TIME_TRIM);
    reset_sim();
    accept_noon();
    press(2000, RUN, 2500);                         // screen off: a faster run
    double t_day = T_NOON + (86400.0 - TIME_TRIM) * 1000;  // 12:00 again
    press(t_day - 20000, RUN);
    run_firmware(t_day / 1000 + 30);
    double t = 0;
    for (auto &f : frames_of()) if (!t && f.first > t_day - 15000 && f.second == "12:00") t = f.first;
    check(steady_at(t_day - 5000) == "11:59", "11:59 before (got %s)", steady_at(t_day - 5000).c_str());
    check(t && fabs(t - t_day) < 60, "24 h of the clock take %.2f s, expected %d", (t - T_NOON) / 1000, 86400 - TIME_TRIM);
    check_frames_valid();
}
#endif

#define SCENARIOS_85 \
    {"first_set", scen85_first_set}, {"wrap", scen85_wrap}, {"clock", scen85_clock}, \
    {"chord0", scen85_chord0}, {"chord1", scen85_chord1}, {"chord2", scen85_chord2}, {"chord3", scen85_chord3}, \
    {"chord_short", scen85_chord_short}, {"reset_time", scen85_reset_time}, {"cycle", scen85_cycle}, \
    {"ready", scen85_ready}, {"stop", scen85_stop}, {"hour", scen85_hour}, \
    {"dim", scen85_dim}, {"off", scen85_off}, {"off_count", scen85_off_count}
