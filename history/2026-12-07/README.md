# Hardware history — 2026-12-07

Historical, not for fabrication. The current boards are
[Motor Rev D](../../motor-board/rev-d-review/README.md) and
[Monitor Rev B](../../monitor/rev-b-review/README.md).

Motor Rev B and Rev C review trees were moved here without changing their tracked
contents. Checkpoint `5d86a2d` retains them at their original paths. To reopen or
regenerate an older design, restore that checkpoint into a separate checkout;
relative footprint and script dependencies assume the original directory layout.
The original Rev A native projects and shared libraries remain in place because
current review tools use them. Root `panel/` and `bom.csv` are also Rev A material,
not the current fabrication set.

[Manifest](manifest.json) hashes the verbatim README snapshots in `originals/`.
Links inside those copies use their original repository-relative locations.
