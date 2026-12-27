// Exact refactor oracle for original and opt-in formant compile profiles.
// Deterministic dual-channel probes include automation, drive, bypass and tails.
#include <VoiceEngine.h>
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdio>
#include <cstdlib>
template <class T> void emit(T value) {
    if (!std::isfinite(double(value)))
        std::abort();
    std::fwrite(&value, sizeof(value), 1, stdout);
}

int main() {
    for (float rate : {8000.f, 44100.f, 48000.f, 96000.f, 192000.f}) {
        vox::Engine dsp;
        vox::Controls p;
        dsp.prepare(rate);
        emit(rate);
        emit(vox::Engine::latency);
        for (int epoch = 0; epoch < 6; ++epoch) {
            p.pitch = float((epoch % 3 - 1) * 5);
            p.formant = float((epoch % 3 - 1) * 3);
            p.drive = float(epoch) * .18f;
            p.mix = epoch == 1 ? .47f : 1.f;
            p.gain = epoch == 2 ? .7f : 1.f;
            p.mode = epoch % 3;
            p.link = epoch == 2;
            p.bypass = epoch == 3;
            if (epoch == 4)
                dsp.reset(p);
            for (int i = 0; i < 18000; ++i) {
                double t = i / double(rate);
                float l = epoch == 5
                              ? 0.f
                              : float(.31 * std::sin(691.15 * t) + .11 * std::sin(1382.3 * t));
                float r = epoch == 5 ? 0.f : float(.23 * std::cos(1087.4 * t));
                if (i == 7)
                    l += .8f;
                float ol, orr;
                dsp.tick(l, r, ol, orr, p);
                emit(ol);
                emit(orr);
            }
        }
    }
}
