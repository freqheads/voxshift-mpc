# VoxShift VST3 notices

VoxShift's source uses the MIT license supplied as `VoxShift-LICENSE.txt`.
The bundled MPC Plugin SDK uses the MIT license supplied as
`VoxShift-MPC-SDK-LICENSE.txt`. The shared DSP Lab blocks use the MIT license
in `DSP-Lab-LICENSE.txt`.
The current DSP Lab source is pinned to
[`58b0d3df78611089b80d910fad3a3295360c69d2`](https://github.com/freqheads/dsp-lab/tree/58b0d3df78611089b80d910fad3a3295360c69d2)
by the repository requirements. Compiled plugins include the required shared
code and need no Python package installed on the audio device.

This desktop build uses JUCE 8.0.12. JUCE modules are dual-licensed under AGPLv3
or an applicable commercial JUCE license. See `JUCE-LICENSE.md`, the upstream
[JUCE license](https://github.com/juce-framework/JUCE/blob/8.0.12/LICENSE.md), and
[AGPLv3](https://www.gnu.org/licenses/agpl-3.0.html). The project's MIT license
does not replace JUCE's license or grant commercial JUCE rights. Choose and
comply with the JUCE license appropriate to your distribution.

The MPC standalone build does not include JUCE. No other plugin's source,
binary, installer, activation system or artwork is distributed by VoxShift.
