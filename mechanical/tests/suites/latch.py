"""Suite: a bolted bridge latch that clamps a sensor down onto its seat (owner 2026-12-03, rangefinder): in front of
the header tab with a clearance in the owner range, legs clear of the body, the ceiling on the body, a preload gap
under the flanges, a tab in the top canal, through-bolts with a nut under the shelf. The gate measures the model.

Bind it with a subclass and a fixture `latch_subject` that gives (assembly, components, design file, gates) where
gates has `latch_findings(asm, comp, cfg)`, `latch_measures(asm, comp, cfg)`, `removal_path(asm, cfg)` and
`rebuild(cfg)`.
"""

import copy

import pytest
from build123d import Box, Compound, Pos


class LatchSuite:
    label = "latch"

    def changed(self, subject, fn):
        """A copy of the assembly with the latch changed by fn(latch) -> shape."""
        out = []
        for p in subject[0].children:
            q = fn(p) if p.label == self.label else copy.copy(p)
            q.label, q.color = p.label, p.color
            out.append(q)
        return Compound(children=out)

    def test_latch_passes(self, latch_subject):
        asm, comp, cfg, g = latch_subject
        assert g.latch_findings(asm, comp, cfg) == []

    def test_header_gap_is_in_the_owner_range(self, latch_subject):
        asm, comp, cfg, g = latch_subject
        m = g.latch_measures(asm, comp, cfg)
        assert m["header_gap"] == pytest.approx(cfg["latch_header_gap"])
        assert cfg["latch_header_gap_min"] <= m["header_gap"] <= cfg["latch_header_gap_max"]

    @pytest.mark.parametrize("gap", [1.5, 4.5])
    def test_header_gap_outside_the_range_fails(self, latch_subject, gap):
        _, comp, cfg, g = latch_subject
        c = {**cfg, "latch_header_gap": gap}
        assert any("header" in f.message for f in g.latch_findings(g.rebuild(c), comp, c))

    def test_legs_clear_the_body(self, latch_subject):
        asm, comp, cfg, g = latch_subject
        m = g.latch_measures(asm, comp, cfg)
        assert min(m["leg_gaps"]) == pytest.approx(cfg["rf_fit"])

    def test_leg_on_the_body_fails(self, latch_subject):
        asm, comp, cfg, g = latch_subject
        m = g.latch_measures(asm, comp, cfg)
        b = m["latch_box"]
        rf = comp["rangefinder"]
        pad = Pos((b.min.X + b.max.X) / 2, rf.body_y / 2 + 0.1, m["ceiling_z"] - 5) * Box(b.size.X, 0.6, 4)
        errs = g.latch_findings(self.changed(latch_subject, lambda p: p + pad), comp, cfg)
        assert any("leg" in f.message for f in errs)

    def test_ceiling_is_on_the_body(self, latch_subject):
        asm, comp, cfg, g = latch_subject
        m = g.latch_measures(asm, comp, cfg)
        assert m["ceiling_z"] == pytest.approx(m["body_top_z"])

    def test_raised_latch_fails(self, latch_subject):
        """0.5 mm higher: the ceiling does not touch the body, the bolts cannot clamp it."""
        _, comp, cfg, g = latch_subject
        errs = g.latch_findings(self.changed(latch_subject, lambda p: Pos(0, 0, 0.5) * p), comp, cfg)
        assert any("ceiling" in f.message for f in errs)

    def test_preload_gap_under_the_flanges(self, latch_subject):
        asm, comp, cfg, g = latch_subject
        assert g.latch_measures(asm, comp, cfg)["flange_gap"] == pytest.approx(cfg["latch_preload"])

    @pytest.mark.parametrize("gap", [0.0, 0.8])
    def test_preload_gap_outside_its_range_fails(self, latch_subject, gap):
        _, comp, cfg, g = latch_subject
        c = {**cfg, "latch_preload": gap}
        assert any("preload" in f.message for f in g.latch_findings(g.rebuild(c), comp, c))

    def test_top_tab_is_in_the_top_canal(self, latch_subject):
        asm, comp, cfg, g = latch_subject
        rf = comp["rangefinder"]
        m = g.latch_measures(asm, comp, cfg)
        t = m["tab_box"]
        assert t.size.X == pytest.approx(cfg["rf_tab_l"]) and t.size.Z == pytest.approx(cfg["rf_tab_h"])
        assert t.min.X >= m["body_front_x"] - rf.canal_len and t.max.X <= m["body_front_x"]

    def test_top_tab_off_center_fails(self, latch_subject):
        asm, comp, cfg, g = latch_subject
        t = g.latch_measures(asm, comp, cfg)["tab_box"]
        cut = Pos(t.center().X, t.center().Y, t.center().Z) * Box(t.size.X + 0.2, t.size.Y + 0.2, t.size.Z)
        moved = Pos(t.center().X, 2.0, t.center().Z) * Box(t.size.X, t.size.Y, t.size.Z)
        errs = g.latch_findings(self.changed(latch_subject, lambda p: p - cut + moved), comp, cfg)
        assert any("top tab" in f.message for f in errs)

    def test_bolt_holes_line_up_and_the_bolt_is_a_store_length(self, latch_subject):
        asm, comp, cfg, g = latch_subject
        m = g.latch_measures(asm, comp, cfg)
        assert len(m["bolt_axes"]) == 2
        b = comp["bolt.latch"]
        assert m["bolt_length"] in b.lengths and m["bolt_length"] >= b.min_length(m["grip"])

    def test_small_flange_fails_the_head_margin(self, latch_subject):
        _, comp, cfg, g = latch_subject
        c = {**cfg, "latch_flange_edge": 2.5}
        assert any("head" in f.message for f in g.latch_findings(g.rebuild(c), comp, c))

    def test_latch_is_inside_the_shelf_outline(self, latch_subject):
        asm, comp, cfg, g = latch_subject
        m = g.latch_measures(asm, comp, cfg)
        b, s = m["latch_box"], m["shelf_box"]
        assert s.min.X <= b.min.X and b.max.X <= s.max.X and s.min.Y <= b.min.Y and b.max.Y <= s.max.Y

    def test_deck_lifts_off_past_the_latch(self, latch_subject):
        asm, _, cfg, g = latch_subject
        assert g.removal_path(asm, cfg) == []

    def test_latch_over_the_deck_fails_the_removal_path(self, latch_subject):
        """A latch part that reaches back over the deck blocks the deck lift: MECH-PATH must see the latch."""
        asm, comp, cfg, g = latch_subject
        m = g.latch_measures(asm, comp, cfg)
        deck = next(p for p in asm.children if p.label == "deck").bounding_box()
        b = m["latch_box"]
        arm = Pos((deck.max.X - 10 + b.min.X) / 2, 0, b.max.Z - 1) * Box(b.min.X - deck.max.X + 10 + 1, 10, 2)
        assert g.removal_path(self.changed(latch_subject, lambda p: p + arm), cfg) != []

    def test_bolt_near_the_shelf_edge_fails_the_nut_margin(self, latch_subject):
        """Thick latch walls push the bolts out to the shelf edge: the nut has no full margin under the shelf."""
        _, comp, cfg, g = latch_subject
        c = {**cfg, "latch_wall": 8.0}
        assert any("nut" in f.message for f in g.latch_findings(g.rebuild(c), comp, c))

    def test_extra_hole_in_the_extension_fails(self, latch_subject):
        """Only the latch holes may be past the chassis face (MECH-ANCHOR leaves that zone to MECH-LATCH)."""
        from build123d import Cylinder

        asm, comp, cfg, g = latch_subject
        anchor = f"anchor_{cfg['rf_end']}"
        ch = comp["chassis"]
        x = ch.center_x + ch.span / 2 + 3.0
        hole = Pos(x, -35.0, ch.shelf_top_z - ch.anchor.shelf_t / 2) * Cylinder(1.5, ch.anchor.shelf_t + 1)
        out = []
        for p in asm.children:
            q = p - hole if p.label == anchor else copy.copy(p)
            q.label, q.color = p.label, p.color
            out.append(q)
        assert any(
            "holes past the chassis face" in f.message for f in g.latch_findings(Compound(children=out), comp, cfg)
        )

    def test_flange_strain_is_within_the_material_limit(self, latch_subject):
        """Closing the preload gap bends each flange as a cantilever from the leg to the bolt: root strain
        3 * gap * t / (2 * L^2) must stay within the material limit (mech-reviewer 2026-12-03: 0.3 mm gave 5 %)."""
        asm, comp, cfg, g = latch_subject
        m = g.latch_measures(asm, comp, cfg)
        lever, t, gap = m["flange_lever"], m["flange_t"], m["flange_gap"]
        assert m["flange_strain"] == pytest.approx(3 * gap * t / (2 * lever * lever))
        assert m["flange_strain"] <= g.strain_max

    def test_large_preload_gap_fails_the_strain(self, latch_subject):
        _, comp, cfg, g = latch_subject
        c = {**cfg, "latch_preload": 0.3}
        assert any("strain" in f.message for f in g.latch_findings(g.rebuild(c), comp, c))
