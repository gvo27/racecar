# JST XH connector (2.5 mm pitch): housing sizes for cable holes

Source: JST XH catalog, page 96, housing table and drawing. Copy read on 2026-12-01: https://www.farnell.com/datasheets/5448.pdf (sha256 `9178ec9a1465f74ed0d50237fa78bbb937093c18bdb5be0431c8966e2cb7b0b7`). The PDF is not stored in the repo.

| Value | mm | Page |
| --- | --- | --- |
| A (pitch x (circuits - 1)) | XHP-4: 7.5 | 96 |
| B | A + 3.2 (XHP-4: 10.7) | 96 |
| C (outside width with the ribs) | A + 4.8 (XHP-4: 12.3) | 96 |
| Depth | 5.7 | 96 (drawing) |
| Height | 7.75 | 96 (drawing) |

Use: `mechanical/config/hardware.toml` `[jst_xh]` (cable holes of the rev3 deck). Not verified on the bench.
