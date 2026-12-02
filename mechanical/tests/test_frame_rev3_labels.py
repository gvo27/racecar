"""Frame rev3: hole size labels (MECH-TEXT). Each bad case changes one label or one value of the design file."""

import copy
import re

import pytest

from rccar_mech import frame_gates, models
from rccar_mech.models import frame_rev3 as model
from rccar_mech.parts import label as label_part

ROLES = ("lock.deck", "board.power", "board.compute", "sensor.lidar", "screw.lidar")


@pytest.fixture(scope="module")
def built():
    cfg = models.config("frame_rev3")
    facts, comp = model.resolve(cfg)
    return model.build(cfg), cfg, facts, comp


def errs(built, cfg=None, rebuild=False, print_cfg=None):
    asm, c, facts, comp = built
    cfg = cfg or c
    f = {**facts, "print.toml": print_cfg or facts["print.toml"]}
    if rebuild:
        asm = model.assemble_all(comp, cfg, f)
    sub = {r: comp[r] for r in ROLES}
    return frame_gates.text(asm, cfg, sub, comp["chassis"], f["hardware.toml"], f["print.toml"])


def changed(built, group, **change):
    cfg = copy.deepcopy(built[1])
    lb = next(x for x in cfg["labels"] if x["group"] == group)
    lb.update(change)
    return cfg


def test_labels_pass(built):
    assert errs(built) == []


def test_each_group_has_a_label_with_a_kind(built):
    cfg = built[1]
    assert {lb["group"] for lb in cfg["labels"]} == set(frame_gates.LABEL_GROUPS)
    kinds = {re.search(r"(CLR|INS|PIL)", lb["text"]).group(1) for lb in cfg["labels"]}
    assert kinds == {"CLR", "INS", "PIL"}


def test_font_comes_from_the_pinned_matplotlib(built):
    path = label_part.font_path(built[1])
    assert "matplotlib" in path and path.endswith(built[1]["label_font"])


# ---- bad cases --------------------------------------------------------------------------------------------------


def test_wrong_size_fails(built):
    cfg = changed(built, "pi", text="M2.5 PIL Ø2.5")
    assert any("the holes are 'M2.5 PIL Ø2.2'" in f.message for f in errs(built, cfg))


def test_missing_label_fails(built):
    cfg = copy.deepcopy(built[1])
    cfg["labels"] = [lb for lb in cfg["labels"] if lb["group"] != "lidar"]
    assert any(f.where == "lidar" and "no label" in f.message for f in errs(built, cfg))


def test_label_on_the_wrong_group_fails(built):
    """The Pi label text on the board group: the board holes are M3 inserts."""
    cfg = changed(built, "pcb", text="M2.5 PIL Ø2.2")
    assert any("the holes are 'M3 INS Ø4.0'" in f.message for f in errs(built, cfg))


def test_text_off_the_deck_fails(built):
    cfg = changed(built, "pcb", y=-85.0)
    assert any("off the deck" in f.message for f in errs(built, cfg, rebuild=True))


def test_text_over_a_hole_fails(built):
    cfg = changed(built, "pcb", x=-14.0, y=-10.0)
    assert any("over a hole" in f.message for f in errs(built, cfg, rebuild=True))


def test_text_too_near_a_hole_fails(built):
    """The board label 1 mm from the center JST slot (slot edge y -3.45, label half length 22.85): less than
    min_wall."""
    cfg = changed(built, "pcb", y=-27.3)
    assert any("from a hole or pocket" in f.message for f in errs(built, cfg, rebuild=True))


def test_text_under_a_board_fails(built):
    cfg = changed(built, "pcb", x=-50.0, y=-20.0)
    assert any("hidden under ref_pcb_rev3" in f.message for f in errs(built, cfg, rebuild=True))


def test_thin_stroke_fails(built):
    cfg = copy.deepcopy(built[1])
    cfg["label_size"] = 4.0
    assert any("mean stroke" in f.message for f in errs(built, cfg, rebuild=True))


def test_not_engraved_fails(built):
    """The model without the engraving (labels only in the design file used by the gate)."""
    _, cfg, facts, comp = built
    bare = copy.deepcopy(cfg)
    bare["labels"] = []
    asm = model.assemble_all(comp, bare, facts)
    sub = {r: comp[r] for r in ROLES}
    out = frame_gates.text(asm, cfg, sub, comp["chassis"], facts["hardware.toml"], facts["print.toml"])
    assert any("not engraved" in f.message for f in out)


def test_label_next_to_the_wrong_group_fails(built):
    """The Pi label in the gap next to the board front holes: the board holes are nearer than the Pi holes."""
    cfg = changed(built, "pi", x=-14.0, y=59.5, rot=90.0)
    assert any("nearer to the pcb holes" in f.message for f in errs(built, cfg, rebuild=True))


def test_label_far_from_its_group_fails(built):
    cfg = copy.deepcopy(built[1])
    cfg["label_reach"] = 3.0
    assert any("limit 3.0" in f.message for f in errs(built, cfg))


def test_shallow_engraving_fails(built):
    cfg = copy.deepcopy(built[1])
    cfg["label_depth"] = 0.1
    assert any("mm deep <" in f.message for f in errs(built, cfg, rebuild=True))
