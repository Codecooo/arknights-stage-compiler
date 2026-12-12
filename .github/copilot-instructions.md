# Repository guidance for GitHub Copilot

Before making changes, read the repository-root [`AGENTS.md`](../AGENTS.md) and follow it. It defines the product goal, current code context, source/normalized model boundaries, game-data handling rules, implementation priorities, testing expectations, and definition of done.

This repository is an offline UV-managed Python compiler for Arknights Tactical Hub. Implement working code and tests rather than stopping at a plan. Preserve the existing project structure and user changes. The Kengxxiao game-data checkout is external input: do not download, vendor, or commit it. Never silently discard battle-data semantics or claim support for mechanics the compiler does not understand.
