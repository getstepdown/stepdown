# Audit candidate fixture checks — synthetic, $0

Candidate core PR #14 at `29d9b1f`, **not merged main**. Six formats expanded
from our own templates to 1,801 rows each, with refusals/missing fields, duplicate,
JSON/casing variants and a second prompt. No third-party log text is committed.

| Format | Default command | Retained main step | Other step | Dropped |
|---|---|---:|---:|---|
| Native | pass | 1,798 | 1 | 2 missing/structured |
| OpenAI | pass | 1,798 | 1 | 1 refusal, 1 missing user |
| Anthropic | pass | 1,797 | 1 | 1 refusal, 1 missing user, 1 tool use |
| Langfuse | pass | 1,798 | 1 | 2 missing/structured |
| LangSmith `outputs.output` map | **exit 2** | 0 | 0 | structured output default unsupported |
| Individual OTel span | pass | 1,798 | 1 | 2 missing messages |

LangSmith succeeds with explicit `--output-field outputs.output`. Preserve this
failure case and document the field mapping rather than silently rewrite exports.
Native uses `--step-key meta.system` so prompt metadata is not mixed. All commands
use lenient/case-insensitive import, a 2% target, $0 hypothetical teacher price and
synthetic labels. Exact sanitized aggregate import counts and command arguments
are in [summary.json](summary.json). Audit files/artifacts containing synthetic
request text stay ignored under data/validation/. No live-export compatibility or
customer savings is inferred. Recheck on main after the core PR lands.
