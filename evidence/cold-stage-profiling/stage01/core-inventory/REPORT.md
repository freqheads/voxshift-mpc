No owned crash dump candidate was found in the configured handler location. /data/coredumps, /data/coredumps.enabled and /usr/lib/az01-coredump/choose-dump-directory were all absent. The handler strings name compressed .core.zst files and .metadata companions with process-name/UTC prefixes; no such file contents were opened.

Recommendation: **delete nothing**. No verified owned candidate path, inode/device ID, matching comm/timestamp or payload bytes could be identified. This is a limited configured-root inventory, not proof that no dump exists elsewhere.

Automatic approval review rejected the optional shallow /root, /tmp, /var/tmp core/probe metadata fallback because it exceeded the owned diagnostic scope. That scan did not execute and was not bypassed. Exact rejection and successful read-only receipts are retained beside inventory-result01.json.
