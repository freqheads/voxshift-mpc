# Research for rolling adaptive efficiency

This campaign improves the existing rolling adaptive composition: one shared
pitch-analysis reference, two stereo waveform models and no fixed output queue.
The sound-error limits and real-time callback budget are separate gates.
Studio remains the ordinary default while candidates are evaluated.

The primary MPC qualification uses **44.1 kHz and 128 frames**, a callback
period of `128 / 44100 = 2.902494 ms`. Retained 48 kHz experiments have their
own `2.666667 ms` deadline and cannot establish performance at 44.1 kHz.
Callback execution cost, fixed audio buffering, pitch acquisition and physical
monitoring delay are measured separately. The rolling path removes the original
2,048-sample output queue; this alone establishes neither immediate transformed
response nor a successful callback deadline.

The previous campaign is merged in VoxShift main `3f1bb75` and DSP Lab main
`eecbea6`. The new experiments start from those sources and the existing
immutable runtime pin `9f0ef1e3e25f8ff4f285fbb8b0792a1737a77644`.
Original exactness studies, failed experiments and source freezes retain their
original meanings. This campaign permits prospectively bounded numerical error.

## Fractional-delay interpolation

Fractional sample coordinates still require interpolation. The proposed
adaptation selects a less expensive interpolation kernel when current evidence
supports it. Raw-history capture and immutable periodic tables require different
evidence: an old table spectrum cannot certify newly arriving input bandwidth.
Tests must include high-frequency bursts, consonant-like transients, stale
evidence, reader changes and the full-cost fallback path.

The full paper **Vesa Välimäki and Timo I. Laakso, “Principles of fractional
delay filters,” ICASSP 2000, vol. 6, pp. 3870–3873**, discusses centered FIR
design and polynomial Farrow implementations. Its low-order examples illustrate
the bandwidth/error tradeoff; they provide no VoxShift performance result.
See [DOI:10.1109/ICASSP.2000.860248](https://doi.org/10.1109/ICASSP.2000.860248)
and the [author-hosted paper](http://users.spa.aalto.fi/vpv/publications/icassp00-fd.pdf).
The author-hosted full text was reviewed on 2026-12-24.

Two foundational references provide context:

- **C. W. Farrow, “A continuously variable digital delay element,” ISCAS 1988,
  vol. 3, pp. 2641–2645.**
  [DOI:10.1109/ISCAS.1988.15483](https://doi.org/10.1109/ISCAS.1988.15483).
- **Timo I. Laakso, Vesa Välimäki, Matti Karjalainen and Unto K. Laine,
  “Splitting the unit delay—Tools for fractional delay filter design,” IEEE
  Signal Processing Magazine 13(1), 30–60, 1996.**
  [DOI:10.1109/79.482137](https://doi.org/10.1109/79.482137).

Their bibliographic records and indexed abstracts were checked. The original
full texts were not reviewed in this campaign; implementation details are
grounded in the full 2000 review and independent numerical tests.

Recent work **Wenjing Zhou, Mingwei Shen, Min Xu, Guodong Han and Yudong Zhang,
“Sparsity-optimised farrow structure variable fractional delay filter for
wideband array,” IET Signal Processing 17(6), e12228, 2023** describes coefficient
symmetry and sparsity/order optimization in its abstract.
[DOI:10.1049/sil2.12228](https://doi.org/10.1049/sil2.12228).
Metadata and the indexed abstract were reviewed; the publisher full text was
unavailable. It is a research lead. No implementation of its named optimizer,
content-adaptive audio selector or ARM speedup is claimed here.

Other recent communication/FPGA papers address different signal domains and
topologies. Their operation counts, communication-error measures and synthesis
figures are not audio-quality or CPU measurements for this plugin.

## Cached polynomial interpolation

The cached interpolation experiment uses the Farrow principle described above:
prepare fixed FIR basis filters, then combine their results at a fractional
coordinate. DSP Lab projects the existing normalized 64-tap/1,024-phase
coefficient bank onto a degree-nine Chebyshev basis during setup. This projection
fits interpolation coefficients; it does not fit audio or measured output errors.
Ten double-precision basis results are cached per incoming stereo frame and
evaluated with Clenshaw recurrence when the rolling model reads past samples.

The original recurrence reference is **C. W. Clenshaw, “A note on the summation
of Chebyshev series,” Mathematics of Computation 9(51), pp. 118–120, 1955**.
[DOI:10.1090/S0025-5718-1955-0071856-0](https://doi.org/10.1090/S0025-5718-1955-0071856-0).
The publisher-deposited Crossref record verifies the citation; its current
journal label is Mathematics of Computation. The original full text was not
reviewed here because both AMS access attempts returned 403.

The original raw history remains the sole sample owner. Published cache frames
carry source epochs and reset identity; missing, stale, unsafe or unsupported
frames use the complete original interpolation path. Sample coordinates,
history support, model geometry and capture cadence stay unchanged. This
reduces repeated convolution work without adding an output queue or changing
the audible bandwidth. Its preparation, always-on prefilter, cache traffic,
polynomial evaluation and fallback all count toward callback cost.

The cache, projection, ownership checks and numerical policy are independently
derived engineering choices. The cited fractional-delay literature supports
the general structure; it supplies no guarantee for these coefficients or this
plugin. Frozen synthetic, high-frequency and quiet-band comparisons qualify only
the tested candidate and tolerance. Natural recordings, independent control
function, startup response, complete native callbacks and listening remain
separate evidence.

The [consumer integration notes](RUNTIME_DSP.md#optional-common-rolling-runtime-profiles)
identify the selected cache policies. Paired-step recombination of Clenshaw
and direct Chebyshev-to-power FIR conversion are local algebraic experiments.
Neither is a published speed claim attributed to Clenshaw or the Farrow
literature. They change evaluation arithmetic, retain the original sample
support, and require their own numerical, complete-consumer and callback gates.
A faster evaluation would not by itself shorten pitch-acquisition context.

## Pitch-tracker accumulation

The new arithmetic study evaluates magnitude-aware compensated accumulation
and explicitly vectorized independent lag updates. The strict arithmetic stays
available. Simpler Kahan and uncompensated variants failed cancellation tests
and are retained as negative results. Kernel agreement does not establish
complete-renderer sound preservation or meeting the MPC callback deadline.

The compensation reference is **A. Neumaier, “Rundungsfehleranalyse einiger
Verfahren zur Summation endlicher Summen,” ZAMM 54, 1974**.
[DOI:10.1002/zamm.19740540106](https://doi.org/10.1002/zamm.19740540106).
The title, author, publication and DOI were verified from the bibliographic
record. The original full text has not been reviewed here; the implementation
is independently checked against the retained strict tracker.

For accurate summation and dot products, see **Takeshi Ogita, Siegfried M. Rump
and Shin’ichi Oishi, “Accurate Sum and Dot Product,” SIAM Journal on Scientific
Computing, 2005**.
[DOI:10.1137/030601818](https://doi.org/10.1137/030601818).
This is a verified bibliographic reference, with no speed claim imported from
the paper. The SIMD layout and policy choices are engineering work in DSP Lab.

The existing difference-function pitch analysis relates to **Alain de Cheveigné
and Hideki Kawahara, “YIN, a fundamental frequency estimator for speech and
music,” Journal of the Acoustical Society of America, 2002**.
[DOI:10.1121/1.1458024](https://doi.org/10.1121/1.1458024).
The rolling newest-pair/oldest-pair implementation, crossing evidence and
VoxShift’s selection policy need their own validation. The citation supplies
algorithm context; it does not establish instantaneous unknown-note acquisition.

## Recent pitch-estimation research

**Alain Riou, Bernardo Torres, Ben Hayes, Stefan Lattner, Gaëtan Hadjeres,
Gaël Richard and Geoffroy Peeters, “PESTO: Real-Time Pitch Estimation with
Self-Supervised Transposition-Equivariant Objective,” Transactions of the
International Society for Music Information Retrieval 8(1), 334–352, 2025**
is a recent peer-reviewed reference.
[DOI:10.5334/tismir.251](https://doi.org/10.5334/tismir.251).
The [publisher full text](https://transactions.ismir.net/articles/10.5334/tismir.251)
was reviewed, including its streamable transform, lag, inference-speed and
buffer-refilling sections. It distinguishes inference throughput from the
context required by the analysis transform. Its published real-time factors
are not measurements on the MPC or guarantees of an immediate new-note estimate.
No neural model is introduced into VoxShift by this review.

A bounded additional check reviewed the full open author preprint of
**Satwinder Singh, Ruili Wang and Yuanhang Qiu, “DeepF0: End-To-End Fundamental
Frequency Estimation for Music and Speech Signals,” ICASSP 2021, pp. 61–65**.
The conference publication is verified separately by
[DOI:10.1109/ICASSP39728.2021.9414050](https://doi.org/10.1109/ICASSP39728.2021.9414050);
the reviewed text is [arXiv:2102.06306v1](https://arxiv.org/abs/2102.06306v1).
Its causal residual convolutions operate within 1,024-sample frames at 16 kHz
(64 ms of input). The paper does not report a hop/timestamp contract, measured
output latency, or inference CPU timing/platform; its RTX 2080 Ti is training
hardware. Causal layers and fewer parameters do not establish streaming
acquisition delay or MPC callback cost. This check supplied no qualifying new
low-delay/CPU method and proposes no replacement tracker.

Two additional verified sources inform alternatives and ambiguity handling:

- **Matthias Mauch and Simon Dixon, “pYIN: A fundamental frequency estimator
  using probabilistic threshold distributions,” ICASSP 2014, pp. 659–663.**
  [DOI:10.1109/ICASSP.2014.6853678](https://doi.org/10.1109/ICASSP.2014.6853678).
- **Philip McLeod and Geoff Wyvill, “A Smarter Way to Find Pitch,” International
  Computer Music Conference Proceedings, 2005.**
  [Proceedings handle](https://hdl.handle.net/2027/spo.bbp2372.2005.107).

For these two papers, primary bibliographic records and indexed abstracts were
reviewed; full text was unavailable. They are research leads, with no claimed
implementation of their complete methods. Candidate work includes properly
filtered analysis decimation and bounded causal alternative-pitch selection.
The former needs independent alias, clock, acquisition and sound-error tests;
the latter is a possible quality guard with no demonstrated CPU saving.

## Recording a research-derived change

Each implemented method must name its supporting source and the specific idea
used, along with any independently derived additions. Record whether evidence
comes from full text, an abstract, a preprint or software documentation. Keep
numerical-error, independent pitch/formant, transient/stereo, listening and
actual callback results distinct. A published method or a fast kernel does not
qualify the complete plugin automatically.

Generic interpolation, accumulation, measurement and benchmark mechanisms
belong in DSP Lab. VoxShift retains the vocal topology, sound tuning, control
mapping, fixture selection and acceptance limits.
