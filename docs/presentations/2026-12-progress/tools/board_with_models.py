"""Copy a .kicad_pcb and add the Pololu module 3D model to each Pololu_D36V50Fx footprint (render only).

The source board stays unchanged. The copy is for `kicad-cli pcb render` with KICAD10_3DMODEL_DIR set to a
folder that holds pololu_d36v50fx.step (tools/pololu_model.py). Offset and rotation put the module body on
the footprint F.Fab outline (pin edge on +X, 2.5 mm header gap). Usage: python board_with_models.py <in> <out>
"""

import sys
from pathlib import Path

MODEL = """\t\t(model "${KICAD10_3DMODEL_DIR}/pololu_d36v50fx.step"
\t\t\t(offset (xyz -8.89 -6.35 2.5))
\t\t\t(scale (xyz 1 1 1))
\t\t\t(rotate (xyz 0 0 90))
\t\t)
\t"""


def main(src: str, dst: str) -> int:
    text = Path(src).read_text()
    out, pos, n = [], 0, 0
    while (k := text.find('(footprint "rc_power:Pololu_D36V50Fx"', pos)) >= 0:
        depth, j = 0, k
        while True:  # find the closing paren of this footprint
            if text[j] == "(":
                depth += 1
            elif text[j] == ")":
                depth -= 1
                if depth == 0:
                    break
            j += 1
        out.append(text[pos:j] + MODEL)
        pos, n = j, n + 1
    out.append(text[pos:])
    Path(dst).parent.mkdir(parents=True, exist_ok=True)
    Path(dst).write_text("".join(out))
    print(f"{dst}: added the Pololu model to {n} footprints")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1], sys.argv[2]))
