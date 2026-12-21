#!/usr/bin/env python3
"""Plot this study's measured 125 Hz/Pitch=0 formant spectra.

This presentation step reads public scalar JSON only. All DSP measurements run
separately in the unchanged DSP Lab functional environment. No audio is loaded,
normalized, fitted or processed here. Requires Matplotlib; use a new output prefix.
"""
import argparse
import json
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--data', type=Path, required=True)
    parser.add_argument('--output-prefix', type=Path, required=True)
    args = parser.parse_args()
    outputs = [args.output_prefix.with_suffix(suffix) for suffix in ('.png', '.svg')]
    if any(path.exists() for path in outputs):
        raise FileExistsError('Use a new figure output prefix')
    data = json.loads(args.data.read_text())
    if data['pitch_st'] != 0 or data['input_f0_hz'] != 125:
        raise ValueError('This figure requires the declared 125 Hz/Pitch=0 cases')
    groups = data['targets']
    if len(groups) != 2:
        raise ValueError('Expected installed and experimental target groups')
    plt.rcParams.update({'font.size': 10, 'svg.fonttype': 'none'})
    fig, axes = plt.subplots(2, 3, figsize=(14, 8), sharex=True, sharey=True)
    colors = {-12: '#007f83', 0: '#3f526a', 12: '#9746c3'}
    for row, group in enumerate(groups):
        curves = {curve['formant_st']: curve for curve in group['curves']}
        if set(curves) != {-12, 0, 12}:
            raise ValueError('Expected all three declared formant cases')
        for column, formant in enumerate((-12, 0, 12)):
            ax = axes[row, column]
            curve, color = curves[formant], colors[formant]
            ax.plot(data['input']['frequencies_hz'], data['input']['levels_dbfs'],
                    color='#aeb6be', linewidth=1, linestyle=':', label='Input')
            ax.plot(curve['frequencies_hz'], curve['levels_dbfs'],
                    color=color, linewidth=1.4, marker='.', markersize=3.5,
                    label='Actual output')
            ratio = 2 ** (formant / 12)
            for frequency in (800 * ratio, 1600 * ratio, 3200 * ratio):
                ax.axvline(frequency, color=color, alpha=.3, linewidth=.9, linestyle='--')
            ax.set_title(f"{group['label']}\nFormant {formant:+d} st; expected {ratio:g}x", fontsize=11)
            ax.set_xscale('log', base=2)
            ax.set_xlim(125, 8500)
            ax.set_ylim(-110, 0)
            ax.set_xticks([125, 250, 500, 1000, 2000, 4000, 8000],
                          ['125', '250', '500', '1k', '2k', '4k', '8k'])
            ax.grid(True, color='#e5e8eb', linewidth=.6)
            ax.set_axisbelow(True)
            if column == 0:
                ax.set_ylabel('Harmonic peak amplitude (dBFS)')
            if row == 1:
                ax.set_xlabel('Frequency (Hz)')
    axes[0, 0].legend(loc='upper right', frameon=False)
    fig.suptitle('VoxShift signal contents: formant movement with Pitch held at zero',
                 fontsize=16, y=.99)
    fig.text(.5, .925, '125 Hz harmonic source; 48 kHz audio; unchanged output levels',
             ha='center', fontsize=11)
    fig.text(.06, .035,
             'Dots: Hann-windowed output projections on the source harmonic grid. '
             'Dashed guides: expected envelope-feature frequencies, not detected peaks.\n'
             'Steady region: frames 48000–144000. Independent pitch estimates and '
             'confidence limits are reported separately. Full scalar levels accompany this figure.',
             fontsize=9, va='bottom')
    fig.tight_layout(rect=(.015, .1, 1, .91))
    args.output_prefix.parent.mkdir(parents=True, exist_ok=True)
    for path in outputs:
        fig.savefig(path, dpi=170)
        if path.suffix == '.svg':
            # Matplotlib leaves spaces at path-line ends; keep the checked-in
            # text export clean without changing SVG coordinates or content.
            path.write_text('\n'.join(line.rstrip() for line in path.read_text().splitlines()) + '\n')
    plt.close(fig)
    print(json.dumps({'outputs': [str(path) for path in outputs],
                      'matplotlib': matplotlib.__version__, 'audio_loaded': False}))


if __name__ == '__main__':
    main()
