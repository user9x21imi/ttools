# Windows build update policy

After every Windows product code or configuration change, update the installed
suite from the same repository/worktree before reporting completion. The
installed launcher must point to the active suite release, and the release's
app catalog must point to the updated application build. Verify both the
launcher command and the selected application through the real Windows TUI.

Do not replace this with a standalone editable component install when the
suite is available; editable installs may be used only for development tests.

Acceptance criterion for every future Windows change: start a fresh PowerShell
session, enter only `ttools` with no arguments, wait for the launcher, select
the target application inside that launcher, and verify that the selected
application is the updated installed build. `--app`, demo/no-splash flags,
direct Python invocation, and direct executable invocation do not satisfy this
criterion.
