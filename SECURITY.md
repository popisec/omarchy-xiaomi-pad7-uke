# Security

**English** · [Español](SECURITY.es.md)

## What counts as a vulnerability here

This repo publishes dumps from the device of an experimental port. A report that
includes data that should **not** be public is a security problem:

- Tokens, API keys, passwords or private session keys.
- WiFi passwords or PSKs.
- Tailscale node keys, host SSH keys or `/etc/shadow`.
- Serial numbers, IMEIs or unique identifiers of the device.
- Private IPs from a home network or from a tailnet that is not an example range.

CI runs `gitleaks` on every push and fails if a secret appears; the binary checker
also blocks vendor blobs.

## How to report it

Open a private issue (**Security advisory**) in this repo, or write to
`popisec@tutamail.com` from the repo page. **Do not open a public issue**
with the data inside: as soon as there is an issue, there is a notification.

Include:

- Which file and which line (or the commit).
- What kind of data it is.
- Whether the data is in the history or only in the latest snapshot.

## What happens next

- It is reviewed as soon as it arrives.
- The data is removed and the history is rewritten if needed (this repo is
  published **without history**, so a new commit is usually enough).
- If the data is a live credential, it is revoked at the source and the relevant party is notified.

## Scope

This repo is documentation and scripts, not software that runs on a server
with third-party data. The issues that matter are **data leaks**,
not bugs in the deployment scripts.

## What is already anonymized

The public snapshot already comes with network and device data replaced:
IPs → `192.0.2.x` / `100.64.0.x`, MAC → `02:00:5e:00:00:xx`, serial →
`SERIE0001`, SSID → `RED-EJEMPLO-n`, passwords → `<CONTRASEÑA…>`, host names →
`PC-PORTATIL` / `SERVIDOR-01`, paths from the original environment →
`/home/USUARIO` (`/home/usuario` in the code) and `~/proyectos/otro-proyecto`;
fingerprints and SSH keys → `SHA256:<huella>` / `<clave publica>`. The USB link `192.168.42.x` is
the real one, but it is the standard RNDIS range on Android.

CI watches for this: `gitleaks` for secrets, `tools/check-privacidad.py` for
paths, IPs, emails and MACs, `tools/check-manifests.py` to make sure the
deployment manifests match, and `tools/check-assets.sh` for the files
published as a release (a compressed asset is invisible to the other
checks).
