# Documentation provenance

The consolidation moves dated studies next to their measurements and release
receipts out of the human guide directory. No DSP, metric JSON, candidate patch,
or experiment result was changed. Markdown links were repaired for the new locations.

`relocations.json` maps old paths to new ones and records original/current hashes.
`before-consolidation.tar.gz` contains the exact original document bytes, including
every file previously under `docs/` and existing Markdown changed by the cleanup.
Use it when checking an older evidence hash or literal historical path. It
contains documents/logs only, not audio or vendor binaries. Ordinary readers
should start at [the documentation guide](../../docs/README.md).

Archived manifests keep acquisition-time paths and hashes. Moving a report does
not establish that a referenced local capture or build still exists. No missing
audio was regenerated and no experiment was rerun during this consolidation.
