---
description: Initialize an Apply Anywhere workspace (.apply-anywhere/profile.json, targets.csv, applications.db, runs/).
---

Initialize Apply Anywhere in the current workspace by running the bundled engine:

1. Run `python "<PLUGIN_ROOT>/skills/apply-run/scripts/apply_anywhere.py" init` (resolving `<PLUGIN_ROOT>` from the installed plugin directory).
2. Confirm that `.apply-anywhere/profile.json`, `.apply-anywhere/targets.csv`, and `.apply-anywhere/applications.db` were created.
3. Prompt the user to run `/addinfo` next to populate their personal, academic, and document paths.
