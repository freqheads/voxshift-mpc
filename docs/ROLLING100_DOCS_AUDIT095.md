# Maintained guide and skill audit

Worker095 updated the maintained product, build, developer and API guides for
the current source selection. Existing source-bound study reports and their
pins, failures, thresholds and output identities were left unchanged.

The README and user guide still describe the default Studio build. They retain
the plugin's vocal purpose, MPC/VST3 support, screenshots and guide links,
without naming a comparison effect or summarizing visible artwork materials.
Experimental rolling builds are explicitly separate from that default.

The [build guide](BUILD.md#experimental-rolling-builds) and new
[renderer API](api/renderers.md) cover common rolling versus independent guided
stereo, compile options, source-level preparation, metadata, component getters,
ownership and research-observer boundaries. The original independent-note
criterion remains false outside the common-source contract. Zero output queue
is distinguished from pitch acquisition, model history, transformed response,
callback cost and physical monitoring latency. The measured MPC deadline
failure and remaining listening/quality gates remain visible.

Active DSP Lab guidance points to the authoritative requirements files and the
maintained runtime API. The audit found conflicting build/development pins;
the coordinator aligned the build requirement separately. A maintained
[root source skill](../SKILL.md) now routes usage, development, builds,
installation and comparison work through these guides. It requires DSP Lab for
all reusable mechanisms, preserves control/state contracts, keeps private
vocals on the Mac and requires fresh saved-project confirmation before an MPC
app restart. No protected skill installation occurred.

Validation checked 211 relative file targets and 33 Markdown anchors with no
missing targets. The build script's help parser confirms all three documented
renderer choices without starting a build. Maintained user/developer guides
contain no explicit comparison-effect name. The source skill's two plain
frontmatter fields pass direct format, naming, length and placeholder checks.
The supplied `quick_validate.py` could not run its validation because PyYAML
was absent in both attempted interpreters; that setup limit is recorded rather
than reported as an official validator pass.

No build, audio rendering, private recording read, device operation, network,
plugin installation, app restart, default promotion or Git mutation was
performed by this worker. The [scalar audit](../evidence/rolling100/docs-audit095.json)
contains document identities and exact check scope. Private command/check
records are under `/private/tmp/voxshift-rolling100-095`.
