# Contributing

**English** · [Español](CONTRIBUTING.es.md)

This repo is the working notebook of a port: **Arch Linux ARM + Omarchy on the
Xiaomi Pad 7 (`uke`)**. Most of the content is session reports
with the evidence measured on the device. Corrections are worth more than new
reports.

## What is useful

- **Corrections to the reports.** If a datum is wrong (a sha256, a line of
  `uname -a`, a path, the state of a `boot`/`dtbo` pair), fix it and explain
  where the correct datum comes from. The commit hashes cited in the documents
  come from the private origin repo and **do not exist here**: they cannot be verified
  against this history.
- **Reproducible failures.** Open an issue using the template in
  `.github/ISSUE_TEMPLATE/bug_report.yml` and, if you know where the failure comes from,
  the patch or script that fixes it.
- **Portability.** Scripts that assume a specific path, distro or tool;
  or that do not check for errors before continuing.

## What is not useful

- **Vendor dumps.** Neither firmware (`.mdt`/`.bNN`/`.mbn`/`.bin`), nor
  ACDB, nor `.fsm`, nor `.ko` modules, nor images, nor Android `vendor`/`odm`.
  They are referenced by sha256 and origin, never committed to the repo (see `.gitignore` and the
  "What is NOT in the repo" section of BUILD.md).
- **Test reports from the device.** This snapshot is published without
  history, and the device is not reproducible by the reader.

## Report rules

1. **Cite the evidence.** Each technical claim points to the file, log or
   command that supports it. Without that, it is an opinion.
2. **Distinguish measured from assumed.** `medido:` / `supuesto:` / `plan:`
   (measured / assumed / plan). The project separates report (data) from plan (intention); do not mix them.
3. **Do not paste secrets.** No passwords, PSKs, tokens, real home IPs or
   device serial numbers. CI runs `gitleaks` and fails if one appears.
4. **Do not touch the device.** Nobody should flash anything by following this repo
   without first reading `docs/proyecto/REGLAS.md` and the notice in `README.md`. The port can leave
   the tablet unable to boot.

## Style

- Markdown: the main docs (README, ESTADO, BUILD, HARDWARE, layer READMEs) in English with a Spanish `.es.md` copy; reports and the lab notebook under `docs/` in Spanish.
- Scripts in `bash`/`sh` with `set -euo pipefail` where possible.
- Dated file names: `INFORME-<TEMA>-AAAAMMDD.md`.
- License: **GPL-2.0-or-later** (GPL-2.0-only files, such as those from the kernel, keep their own; see `THIRD-PARTY.md`). Files that come from other
  projects keep their original license and header.
