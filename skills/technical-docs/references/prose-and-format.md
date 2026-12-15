# Prose and Format Choice

Use this reference from `technical-docs` when shaping or editing technical writing so every block uses the clearest format for its structure.

## Choose format by information shape

Pick each block format deliberately rather than defaulting to walls of text or endless bullet lists:

| Information shape | Best format | Avoid |
|---|---|---|
| Cause-and-effect explanation or narrative reasoning | Short **prose** paragraphs (2–4 sentences) | Fragmented bullets that hide logical flow |
| Independent items, checks, or ordered actions | Bulleted or numbered **list** (parallel grammar) | Dense inline comma chains inside prose |
| Comparing options across 2+ shared attributes | **Table** with consistent columns | Repeated prose paragraphs saying the same template |
| High-impact warning, irreversible hazard, or key invariant | **Callout** (use sparingly — never stack consecutive callouts) | Burying a destructive hazard mid-paragraph |
| Exact commands, config, signatures, or I/O | Fenced **code** block with explicit language tag | Describing flags only in prose without a runnable sample |

## Technical prose rules

- **Lead with the decision or action.** Put the direct answer in the first sentence; put background after.
- **Use concrete verbs and exact nouns.** Replace filler ("simply", "just", "easily", "robust", "seamless") with verifiable facts or exact behavior.
- **Keep one term per concept.** Match the repository's canonical vocabulary (`GLOSSARY.md` if present); never cycle synonyms for stylistic variety.
- **Match precision to evidence.** State exact versions, defaults, and thresholds where verified; never use vague qualifiers ("fast", "modern", "clean") without a measurable target.
