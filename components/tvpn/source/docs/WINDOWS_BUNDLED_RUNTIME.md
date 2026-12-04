# Windows Bundled OpenVPN Runtime

## Distribution

The suite ships the unchanged official OpenVPN Community MSI at
`components/tvpn/runtime/windows/OpenVPN-2.7.9-I002-amd64.msi` relative to the
extracted suite root (also the runtime cache path in a source checkout). No separately
installed OpenVPN client is required from the user.

## Installation

- If OpenVPN is already ready (GUI present, `OpenVPNServiceInteractive`
  running, current user in `OpenVPN Administrators`), that installation is
  reused. No WinGet and no UAC prompt are used.
- If OpenVPN is missing, the installer requests normal UAC elevation. The
  elevated setup validates the bundled MSI against its pinned SHA256 and
  Authenticode signature before installing it.
- Installation provisions the Interactive Service and drivers system-wide
  before configuring the user group.
- Runtime credentials (certificates, keys, and generated profiles) are created
  per connection and are never bundled or shipped with the suite.

## Shared system components

The OpenVPN Windows service and drivers are system-wide and shared with other
profiles. Suite uninstall must not remove, disable, or alter them, and must not
disrupt other OpenVPN profiles.

## Licenses

The Windows runtime includes the official OpenVPN licenses and corresponding
upstream source material alongside the bundled MSI.

## Verification limits

- Verification on an already-configured machine is not proof of a clean Windows
  installation.
- A real region connection must be confirmed through the tunnel using
  route/interface-bound HTTPS country checks, not installation state alone.
- No clean-Windows installation test or live tunnel test is claimed here.
