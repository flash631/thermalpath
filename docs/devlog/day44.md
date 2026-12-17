# D44 verification record: CI action runtime

Date: 2026-12-17.

The quality workflow now pins the official checkout v7.0.1 and Python setup
v7.1.0 commits. Their manifests declare Node.js 24. This addresses the runtime
compatibility warning emitted by the preceding successful quality run.

The release tags were resolved to full commit IDs in the upstream repositories.
Both commit signatures were reported as verified by GitHub. The release notes,
action manifests and documented runtime requirements were checked against the
existing workflow inputs. A verified signature identifies the signed commit;
it does not establish that all upstream code is free of defects.

The workflow comparison permits exactly two replacements: the action commit
references and their version comments. The triggers, permissions, credential
setting, operating systems, Python version, thread limits, dependency
installation and quality commands are preserved. No numerical source, test,
dependency lock or tolerance changes are included.

The existing complete test suite supplies regression coverage. Local checks
cannot reproduce GitHub's hosted action environment; the repository's Actions
results identify the exact revision tested on Windows and Ubuntu. Source and
wheel archives retain the library's existing distribution boundary, with this
record and the decision included in the source archive.

No new physical measurements or matched external-tool comparisons were made.
The existing numerical evidence keeps its original assumptions and limits.
See [the runtime decision](../decisions/0044-ci-action-runtime.md).
