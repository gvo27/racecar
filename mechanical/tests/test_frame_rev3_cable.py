"""Frame rev3: the cable holes take the whole plug (MECH-CABLE). Each bad case changes one value or one part."""

import copy
import dataclasses

import pytest
from build123d import Box, Pos

from rccar_mech import checks, frame_gates, gates
from rccar_mech.components import Plug
from rccar_mech.models import frame_rev3 as model


@pytest.fixture(scope="module")
def built(frame_rev3_full):
    return frame_rev3_full


def errs(built, asm=None, cfg=None, comp=None):
    a, c, facts, cp = built
    return frame_gates.cable(asm or a, cfg or c, comp or cp, cp["chassis"], facts["print.toml"])


def deck_of(built, cfg=None, comp=None, print_cfg=None):
    _, c, facts, cp = built
    f = dict(facts)
    if print_cfg is not None:
        f["print.toml"] = print_cfg
    return frame_gates.by_label(model.assemble_all(comp or cp, cfg or c, f))["deck"]


def with_deck(built, deck, extra=None):
    _, cfg, facts, comp = built
    return model.assemble_all(comp, cfg, facts, {"deck": deck}, extra)


def hole(cfg, name):
    return next(h for h in cfg["cable_holes"] if h["name"] == name)


def test_cable_holes_pass(built):
    assert errs(built) == []


def test_two_or_three_jst_holes_and_one_usb_eth_hole(built):
    cfg = built[1]
    roles = [h["connector"] for h in cfg["cable_holes"]]
    assert 2 <= roles.count("connector.cable") <= 3
    assert roles.count("connector.usb_eth") == 1


def test_jst_holes_are_on_the_center_line(built):
    cfg = built[1]
    assert all(h["y"] == 0.0 for h in cfg["cable_holes"] if h["connector"] == "connector.cable")


def test_deck_stays_one_solid_with_the_holes(built):
    asm, cfg, _, _ = built
    assert frame_gates.continuity(asm, cfg) == []


# ---- bad cases --------------------------------------------------------------------------------------------------


def test_hole_for_the_wire_only_fails(built):
    comp = built[3]
    wire = Plug("wire", 4.0, 4.0)
    deck = deck_of(built, comp={**comp, "connector.cable": wire, "connector.usb_eth": wire})
    assert any("meets the deck" in f.message for f in errs(built, with_deck(built, deck)))


def test_hole_without_hole_comp_fails(built):
    pr = copy.deepcopy(built[2]["print.toml"])
    pr["limits"]["hole_comp"] = 0.0
    assert any("meets the deck" in f.message for f in errs(built, with_deck(built, deck_of(built, print_cfg=pr))))


def test_blind_hole_fails(built):
    _, cfg, _, comp = built
    h = hole(cfg, "jst_rear")
    floor = Pos(h["x"], h["y"], comp["chassis"].shelf_top_z + 0.5) * Box(20, 20, 1)
    deck = deck_of(built) + floor
    assert any(h["name"] in f.where and "meets the deck" in f.message for f in errs(built, with_deck(built, deck)))


def test_blocked_hole_fails(built):
    _, cfg, _, comp = built
    h = hole(cfg, "jst_center_front")
    block = Pos(h["x"], h["y"], comp["chassis"].shelf_top_z + cfg["deck_t"] + 15) * Box(5, 5, 5)
    asm = with_deck(built, deck_of(built), {"ref_block": block})
    assert any("blocked by ref_block" in f.message for f in errs(built, asm))


def test_hole_near_an_edge_fails(built):
    _, cfg, _, _ = built
    moved = copy.deepcopy(cfg)
    hole(moved, "jst_center_rear")["y"] = -76.0
    _, _, facts, comp = built
    asm = model.assemble_all(comp, moved, facts)
    assert any("from the deck edge" in f.message and "jst_center_rear" in f.where for f in errs(built, asm, moved))


def test_holes_that_touch_fail(built):
    _, cfg, _, _ = built
    moved = copy.deepcopy(cfg)
    hole(moved, "jst_center_front")["x"] = hole(cfg, "jst_center_rear")["x"] + 13.0
    deck = deck_of(built, cfg=moved)
    _, _, facts, comp = built
    asm = model.assemble_all(comp, moved, facts, {"deck": deck})
    assert any("web" in f.message and "jst_center" in f.where for f in errs(built, asm, moved))


def test_hole_too_near_a_lidar_insert_fails(built):
    """jst_center_front moved 7 mm forward: its slot end comes 1.3 mm from the rear lidar insert hole."""
    _, cfg, facts, comp = built
    moved = copy.deepcopy(cfg)
    hole(moved, "jst_center_front")["x"] += 7.0
    asm = model.assemble_all(comp, moved, facts)
    assert any("web" in f.message and "jst_center_front" in f.where for f in errs(built, asm, moved))


def test_blocked_lidar_plug_fails(built):
    _, cfg, _, comp = built
    block = Pos(cfg["lidar_x"] - 35, 0, comp["chassis"].shelf_top_z + cfg["deck_t"] + 20) * Box(5, 5, 5)
    asm = with_deck(built, deck_of(built), {"ref_block": block})
    assert any(f.where == "lidar ports" for f in errs(built, asm))


def test_plug_without_a_size_is_not_checked(built):
    comp = built[3]
    unknown = dataclasses.replace(comp["connector.cable"], width=None)
    with pytest.raises(gates.NotChecked):
        errs(built, comp={**comp, "connector.cable": unknown})


def test_no_part_overlaps(built):
    assert checks.interference(checks.parts(built[0])) == []


def test_hole_under_a_wing_nut_fails(built):
    """The wing nuts stay on while a plug goes through: a hole in a wing nut column is blocked."""
    _, cfg, facts, comp = built
    moved = copy.deepcopy(cfg)
    hole(moved, "jst_rear")["x"], hole(moved, "jst_rear")["y"] = -100.0, 20.0
    asm = model.assemble_all(comp, moved, facts)
    assert any("blocked by ref_wing_rl" in f.message for f in errs(built, asm, moved))


def test_unmeasured_plug_keeps_the_other_findings(built):
    """One plug without a size and another hole with a real error: the error is reported, not hidden as not_checked."""
    _, cfg, facts, comp = built
    unknown = dataclasses.replace(comp["connector.usb_eth"], width=None)
    moved = copy.deepcopy(cfg)
    hole(moved, "jst_center_rear")["y"] = -76.0
    asm = model.assemble_all(comp, moved, facts)
    out = errs(built, asm, moved, comp={**comp, "connector.usb_eth": unknown})
    assert any("from the deck edge" in f.message for f in out)
