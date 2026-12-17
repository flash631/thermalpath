# CI actions on Node.js 24

The quality workflow uses immutable commit references for repository checkout
and Python setup. Its previous action versions declared Node.js 20, which
GitHub has retired from hosted runners. GitHub recommends updating workflows
to actions that declare Node.js 24.

Use `actions/checkout` v7.0.1 at
`3d3c42e5aac5ba805825da76410c181273ba90b1` and `actions/setup-python` v7.1.0 at
`6d4fd22b20465ccc0f7354476588e8df7c9ca0e0`. Both official action manifests
declare `node24`. Full commit references keep the selected code fixed even
if an upstream version tag moves.

The workflow retains its `push` and `pull_request` triggers, read-only repository
permission, disabled credential persistence, Windows and Ubuntu jobs, Python
3.12, thread limits and complete quality command. Checkout's new default
restriction on unsafe fork checkout concerns `pull_request_target` and
`workflow_run`; this workflow uses neither trigger. No override is enabled.
Python setup keeps its default distribution source and receives no mirror or
additional token configuration.

The Node.js 24 actions document a minimum runner version of 2.327.1. The existing
workflow uses GitHub-hosted runners. A local Python test run cannot establish
that an action executes correctly on those runners; the exact revision's two
hosted jobs provide that check.

This change affects CI setup. It adds no thermal model, numerical accuracy
claim, physical validation or external-tool comparison.

References:

- [GitHub's Node.js 20 retirement notice](https://github.blog/changelog/2025-09-19-deprecation-of-node-20-on-github-actions-runners/).
- [Checkout v7.0.1 release](https://github.com/actions/checkout/releases/tag/v7.0.1)
  and [pinned action manifest](https://github.com/actions/checkout/blob/3d3c42e5aac5ba805825da76410c181273ba90b1/action.yml).
- [Python setup v7.1.0 release](https://github.com/actions/setup-python/releases/tag/v7.1.0)
  and [pinned action manifest](https://github.com/actions/setup-python/blob/6d4fd22b20465ccc0f7354476588e8df7c9ca0e0/action.yml).
