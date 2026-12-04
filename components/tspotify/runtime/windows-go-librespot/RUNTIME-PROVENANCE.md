# Windows go-librespot runtime

- Upstream: `https://github.com/devgianlu/go-librespot`
- Release: `v0.10.7`
- Asset: `go-librespot_windows_amd64.tar.gz`
- Archive SHA-256: `15ecdde4b79574ae8d96676c550582450c1de15ecc27e3998621d40d92f93274`
- Extracted `go-librespot.exe` SHA-256: `a55e42877619fd2162bf2fcc381a31814e1a804e8ec98507070362d59afad56e`

This runtime is part of the TTools source release and must be copied into every
Windows bundle. Do not substitute an executable from an installed release or a
different checkout.

The MinGW DLL payload is intentionally kept beside the executable in the
published bundle. Windows Terminal can launch the child with a restricted DLL
search path; colocating these runtime DLLs makes the native player independent
of the launcher's current directory and PATH policy.
