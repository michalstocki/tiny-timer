// Scenarios for the ATtiny85 version.

// The melody as the firmware got it, to know what to expect.
namespace patch {
struct synth_note { uint16_t inc1, inc2, len, gate; };
#include "synth_patch.h"
}
static const double BLOCK_MS = 16 * SAMPLE_US / 1000;
static double melody_ms(void)
{
    double ms = 0;
    for (auto &n : patch::synth_notes) ms += n.len * BLOCK_MS;
    return ms;
}

static void check_frames_valid(void)
{
    int bad = 0;
    for (auto &f : frames_of())
        if (f.second == "?" || f.second.find("OFF") != std::string::npos) bad++;
    check(bad == 0, "every frame decodes to a valid time, drawn with the display on (%d bad)", bad);
    common_checks();
}
#define EXPECT(t, want, what) check(text_at(t) == (want), "%s: %s (got %s)", what, want, text_at(t).c_str())

static int bar_at(double t_ms)
{
    int bar = -1;
    for (auto &e : evlog) if (e.kind == "frame" && e.t / 1000 <= t_ms) bar = e.bar;
    return bar;
}

// strength of one frequency in a piece of the sound
static double level_of(const std::vector<uint8_t> &p, size_t from, size_t n, double hz)
{
    double re = 0, im = 0, mean = 0;
    for (size_t i = 0; i < n; i++) mean += p[from + i] / (double)n;
    for (size_t i = 0; i < n; i++) {
        double a = 2 * M_PI * hz * i * SAMPLE_US / 1e6, w = 0.5 - 0.5 * cos(2 * M_PI * i / n);
        re += (p[from + i] - mean) * w * cos(a);
        im += (p[from + i] - mean) * w * sin(a);
    }
    return sqrt(re * re + im * im) / n;
}

static void check_melody(double t_expected)
{
    check(signals.size() == 1, "one signal (%zu)", signals.size());
    if (signals.empty()) return;
    auto &g = signals[0];
    check(fabs(g.t_ms - t_expected) < 25, "it starts %.0f ms from the exact moment", g.t_ms - t_expected);
    check(fabs(g.end_ms - g.t_ms - melody_ms()) < 5, "it lasts %.0f ms, as in synth_patch.h", g.end_ms - g.t_ms);
    size_t from = 0;
    int k = 0;
    for (auto &n : patch::synth_notes) {
        size_t len = n.len * 16;
        k++;
        if (n.gate && from + len <= g.pcm.size()) {
            double hz = n.inc1 * 1e6 / SAMPLE_US / 65536, on = level_of(g.pcm, from, 2000, hz), other = 0;
            for (auto &o : patch::synth_notes)
                if (o.gate && o.inc1 != n.inc1)
                    other = fmax(other, level_of(g.pcm, from, 2000, o.inc1 * 1e6 / SAMPLE_US / 65536));
            check(on > 3 * other && on > 5, "note %d: %.1f Hz (level %.0f, the other notes' at most %.1f)", k, hz, on, other);
        }
        from += len;
    }
    check(!(PORTB.v & (1 << PB1)) && TCCR1.v == 0, "afterwards the speaker pin is low, Timer1 stopped");
}

static void scen85_setting(void)
{
    printf("scenario: power-on, setting the time 1:00 .. 60:00\n");
    reset_sim();
    press(1000, PLUS);
    press(2000, MINUS);
    press(3000, MINUS);
    press(4000, MINUS);           // stops at 1:00
    press(5000, PLUS, 7000);      // up to 60:00
    press(13000, MINUS, 7000);    // down to 1:00
    run_firmware(22);
    auto fr = frames_of();
    check(!fr.empty() && fr[0].second == "2:00" && fr[0].first < 1000, "first frame is 2:00 after %.0f ms", fr.empty() ? 0 : fr[0].first);
    check(bar_at(900) == 540, "with the complete frame (%d px)", bar_at(900));
    EXPECT(1900, "3:00", "+");
    EXPECT(2900, "2:00", "-");
    EXPECT(4900, "1:00", "- stops at 1:00");
    EXPECT(12500, "60:00", "holding + stops at 60:00");
    EXPECT(21000, "1:00", "holding - stops at 1:00");
    check(signals.empty(), "no signal");
    check_frames_valid();
}

static void scen85_cycle(void)
{
    printf("scenario: 2:00 -> countdown -> signal -> 2:00\n");
    reset_sim();
    press(5000, RUN);                               // start
    press(20000, PLUS, 2000);                       // ignored
    press(30000, MINUS);
    double t0 = 5144;
    run_firmware(130);
    int n = 0, bad = 0, badbar = 0, redraws = 0, prev = 541;
    double maxgap = 0, last_t = 0, max_err = 0;
    bool full = false;
    for (auto &e : evlog) {
        if (e.kind != "frame") continue;
        double t = e.t / 1000;
        if (t < 5100 && e.bar == 540) full = true;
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
    double t_ready = 0, t_end = signals.empty() ? 0 : signals[0].end_ms;
    for (auto &e : evlog) {
        double t = e.t / 1000;
        if (e.kind != "frame" || t < t0 + 120000 + 5) continue;
        if (!t_ready && e.text == "0:00") { zero_ok = true; if (e.bar) zero_bad = true; }
        else if (!t_ready) t_ready = t;
    }
    check(zero_ok && !zero_bad, "0:00 with an empty frame during the signal");
    check(t_ready > t_end && t_ready < t_end + 60, "then 2:00, %.0f ms after the signal", t_ready - t_end);
    EXPECT(129000, "2:00", "and it waits");
    check(bar_at(129000) == 540, "with the complete frame");
    check_frames_valid();
}

static void scen85_stop(void)
{
    printf("scenario: run stops the countdown (2:00), buttons do nothing during the signal\n");
    reset_sim();
    press(1000, PLUS);            // 3:00
    press(2000, RUN);
    press(7000, RUN);             // stop
    press(9000, MINUS);           // 1:00
    press(10000, RUN);            // signal at 70144
    press(70400, RUN);
    press(70900, PLUS);
    run_firmware(80);
    EXPECT(6900, "2:55", "counting");
    EXPECT(8900, "2:00", "stopped");
    check(bar_at(8900) == 540, "with the complete frame");
    EXPECT(71500, "0:00", "during the signal");
    EXPECT(79000, "2:00", "after the signal, not started and not changed");
    check_melody(70144);
    check_frames_valid();
}

static void scen85_hour(void)
{
    printf("scenario: 60:00 countdown\n");
    reset_sim();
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
    EXPECT(3690000, "2:00", "afterwards");
    check_frames_valid();
}

static double event_ms(const char *kind, double from_ms = 0)
{
    for (auto &e : evlog) if (e.kind == kind && e.t / 1000 >= from_ms) return e.t / 1000;
    return -1;
}
static void check_asleep(void)
{
    for (auto &e : evlog)
        if (e.kind == "sleep")
            check(e.text.find("ADCSRA=0x00 TIMSK0=0x00 display_on=0 PCMSK=0x08 GIMSK=0x20") != std::string::npos && TCCR1.v == 0,
                  "asleep: screen, ADC and timers off, only run can wake it (%s)", e.text.c_str());
    bool off = false;
    for (auto &e : evlog) if (e.kind == "cmd" && e.text.find("AE 8D 10") != std::string::npos) off = true;
    check(off, "display and its charge pump switched off");
}

static void scen85_auto_sleep(void)
{
    printf("scenario: deep sleep after 10 minutes without a press\n");
    reset_sim();
    press(300000, PLUS);          // 3:00; the 10 minutes start again
    press(1000000, PLUS, 2000);   // does not wake it up
    press(1100000, RUN);          // wakes it up
    run_firmware(1760);
    double t = event_ms("sleep");
    check(fabs(t - 900000) < 200, "asleep %.2f s after the last press", (t - 300000) / 1000);
    check_asleep();
    double w = event_ms("wake");
    check(fabs(w - 1100000) < 20, "+ does not wake it up, run does (%.1f s)", w / 1000);
    double first = 0;
    for (auto &f : frames_of()) if (!first && f.first > w) first = f.first;
    check(first - w < 500, "picture %.0f ms after the press", first - w);
    EXPECT(1200000, "2:00", "2:00, not started by the waking press");
    t = event_ms("sleep", w);
    check(t > w + 600000 && t < w + 600500, "asleep again %.1f s later", (t - w) / 1000);
    check(init_count == 2, "display started twice (%d)", init_count);
    check_frames_valid();
}

static void scen85_sleep_after(void)
{
    printf("scenario: no sleep while counting down; 10 minutes run from the end of the signal\n");
    reset_sim();
    press(1000, PLUS, 3000);      // more than 10 minutes
    press(5000, RUN);
    run_firmware(5000);
    int m = atoi(text_at(4900).c_str());
    check(m > 20, "%d:00 set", m);
    check(signals.size() == 1, "the signal played (%zu)", signals.size());
    double end = signals.empty() ? 0 : signals[0].end_ms, t = event_ms("sleep");
    check(fabs(end - 5144 - m * 60000.0 - melody_ms()) < 30, "after exactly %d minutes", m);
    check(t > end + 600000 - 50 && t < end + 600200, "asleep %.2f s after the signal", (t - end) / 1000);
    check(sleeping_pd == 1, "once");
    check_frames_valid();
}

static void scen85_long(bool counting)
{
    printf("scenario: run held for 2 s = deep sleep, %s\n", counting ? "while counting down" : "when ready");
    reset_sim();
    if (counting) press(1000, RUN);
    press(5000, RUN, 3000);
    press(200000, RUN, 3000);     // a long press wakes it up and nothing else
    press(210000, RUN);           // the next one starts
    run_firmware(215);
    double t = event_ms("sleep");
    check(t > 8000 && t < 8200, "asleep once run is released (%.0f ms)", t - 5000);
    double off = 0;
    for (auto &e : evlog) if (!off && e.kind == "cmd" && e.text.find("AE ") == 0) off = e.t / 1000;
    check(off > 6900 && off < 7100, "screen off after %.2f s", (off - 5000) / 1000);
    check_asleep();
    check(sleeping_pd == 1, "asleep once (%d)", sleeping_pd);
    check(signals.empty(), "the countdown is gone: no signal");
    EXPECT(209000, "2:00", "awake");
    EXPECT(214000, "1:56", "and the next run starts");
    check_frames_valid();
}
static void scen85_long_ready(void) { scen85_long(false); }
static void scen85_long_count(void) { scen85_long(true); }

#define SCENARIOS_85 \
    {"setting", scen85_setting}, {"cycle", scen85_cycle}, {"stop", scen85_stop}, {"hour", scen85_hour}, \
    {"auto_sleep", scen85_auto_sleep}, {"sleep_after", scen85_sleep_after}, \
    {"long_ready", scen85_long_ready}, {"long_count", scen85_long_count}
