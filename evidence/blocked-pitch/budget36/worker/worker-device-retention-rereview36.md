# Worker36 final retention re-review

Reviewed frozen adapter SHA-256 `b221d9c22d3c49967f9fabd372d1bf1c42a86506688bae9c6570328ea89eb160`; adapter, plan and guard were not changed. The initial inv066 defect is closed in the reviewed control flow. Both per-run removal (line 279 gate) and outer-finally removal (line 367 gate) require complete retention and no sticky stop/retrieval failure. A later successful stop cannot reset that failure state.

Nine local cases passed using the unmodified AST-extracted `one`, `stop_owned`, and original outer exception/finally blocks with an entirely in-memory fake command/remote/filesystem: success; launch timeout; stop timeout; nonzero stop; missing PID; stdout retrieval timeout; nonzero stderr retrieval; local PID identity failure; metadata rejection after full raw retention. Every stop/retrieval/identity-failure case made zero deletion calls, retained the cancellation sentinel/directory, and recorded exact pending paths despite a successful final stop. Missing-PID cancellation protection remains intact.

Metadata parsing happens only after all three raw files have been retained locally. Its injected failure therefore allowed remote cleanup while all original raw bytes remained local; it did not erase unretained evidence.

No remaining defect found within this retention scope. These are adapter decision checks, not real SSH/process/filesystem or device proof. No network, device, SDK import, worker mode or performance run occurred. Detailed cases: `worker-device-retention-rereview36.json`.
