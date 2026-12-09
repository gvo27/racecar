"""Build the progress-update deck from the class template.

Run in the deck image (rccar-deck:local) from the repo root, or with `make deck`:
  python docs/presentations/2026-12-progress/build_deck.py
Inputs: template.pptx and img/ (made by tools/prepare_images.py). Outputs: progress.pptx and
talking-points.md (the same bullets as the speaker notes). Facts are a dated snapshot (2026-12-08);
the repo docs stay their owners.
"""

from pathlib import Path

from lxml import etree
from PIL import Image
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.dml import MSO_LINE
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Emu, Inches, Pt

HERE = Path(__file__).resolve().parent
IMG = HERE / "img"
WEB = IMG / "web"
FOOTER = "Autonomous RC Car  ·  Progress Update"

NAVY = RGBColor(0x16, 0x26, 0x3A)
INK = RGBColor(0x1A, 0x1F, 0x26)
ORANGE = RGBColor(0xF2, 0x8C, 0x28)
TEAL = RGBColor(0x1F, 0x8A, 0x9E)
SLATE = RGBColor(0x5B, 0x6B, 0x7F)
GREEN = RGBColor(0x3B, 0xAA, 0x5C)
RED = RGBColor(0xD6, 0x45, 0x45)
YELLOW = RGBColor(0xE8, 0xB9, 0x31)
LIGHT = RGBColor(0xEE, 0xF2, 0xF6)
MID = RGBColor(0xC9, 0xD2, 0xDC)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)

NOTES: list[tuple[str, list[str]]] = []


# ---------------------------------------------------------------- helpers
def I(v: float) -> Emu:
    return Inches(v)


def text(
    slide,
    s,
    x,
    y,
    w,
    h,
    size=16,
    color=INK,
    bold=False,
    align=PP_ALIGN.LEFT,
    anchor=MSO_ANCHOR.TOP,
    italic=False,
    font=None,
):
    tb = slide.shapes.add_textbox(I(x), I(y), I(w), I(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    tf.vertical_anchor = anchor
    for k, line in enumerate(s.split("\n")):
        p = tf.paragraphs[0] if k == 0 else tf.add_paragraph()
        p.alignment = align
        r = p.add_run()
        r.text = line
        f = r.font
        f.size, f.bold, f.italic = Pt(size), bold, italic
        f.color.rgb = color
        if font:
            f.name = font
    return tb


def box(
    slide,
    x,
    y,
    w,
    h,
    fill=LIGHT,
    line=None,
    s="",
    size=14,
    color=INK,
    bold=False,
    shape=MSO_SHAPE.ROUNDED_RECTANGLE,
    radius=0.12,
    dash=False,
    lw=1.25,
    align=PP_ALIGN.CENTER,
):
    sh = slide.shapes.add_shape(shape, I(x), I(y), I(w), I(h))
    if shape == MSO_SHAPE.ROUNDED_RECTANGLE:
        sh.adjustments[0] = radius
    if fill is None:
        sh.fill.background()
    else:
        sh.fill.solid()
        sh.fill.fore_color.rgb = fill
    if line is None:
        sh.line.fill.background()
    else:
        sh.line.color.rgb = line
        sh.line.width = Pt(lw)
        if dash:
            sh.line.dash_style = MSO_LINE.DASH
    sh.shadow.inherit = False
    tf = sh.text_frame
    tf.margin_left = tf.margin_right = I(0.06)
    tf.margin_top = tf.margin_bottom = I(0.03)
    tf.word_wrap = True
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    for k, line_s in enumerate(s.split("\n") if s else []):
        p = tf.paragraphs[0] if k == 0 else tf.add_paragraph()
        p.alignment = align
        r = p.add_run()
        r.text = line_s
        r.font.size, r.font.bold = Pt(size), bold
        r.font.color.rgb = color
    return sh


def arrow(slide, x1, y1, x2, y2, color=SLATE, w=2.0, head=True, tail=False, dash=False):
    c = slide.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, I(x1), I(y1), I(x2), I(y2))
    c.line.color.rgb = color
    c.line.width = Pt(w)
    if dash:
        c.line.dash_style = MSO_LINE.DASH
    ln = c.line._get_or_add_ln()
    if tail:
        etree.SubElement(ln, qn("a:headEnd"), type="triangle", w="med", len="med")
    if head:
        etree.SubElement(ln, qn("a:tailEnd"), type="triangle", w="med", len="med")
    return c


def poly(slide, pts, color=TEAL, w=3.0, closed=False, fill=None):
    ff = slide.shapes.build_freeform(I(pts[0][0]), I(pts[0][1]), scale=1.0)
    ff.add_line_segments([(I(x), I(y)) for x, y in pts[1:]], close=closed)
    sh = ff.convert_to_shape()
    sh.line.color.rgb = color
    sh.line.width = Pt(w)
    if fill is None:
        sh.fill.background()
    else:
        sh.fill.solid()
        sh.fill.fore_color.rgb = fill
    sh.shadow.inherit = False
    return sh


def picture(slide, path, x, y, w, h, align="center"):
    """Place an image inside the box (x, y, w, h), aspect kept."""
    iw, ih = Image.open(path).size
    s = min(w / iw, h / ih)
    pw, ph = iw * s, ih * s
    px = (
        x + (w - pw) / 2
        if align == "center"
        else (x if align == "left" else x + w - pw)
    )
    py = y + (h - ph) / 2
    return slide.shapes.add_picture(str(path), I(px), I(py), I(pw), I(ph))


def badge(slide, n):
    b = box(
        slide,
        0.6,
        0.5,
        0.7,
        0.7,
        fill=ORANGE,
        s=f"{n:02d}",
        size=22,
        color=WHITE,
        bold=True,
        radius=0.12,
    )
    b.name = "Section badge"


def slide_number(slide, dark=False):
    tb = slide.shapes.add_textbox(I(11.73), I(6.9), I(1.0), I(0.4))
    p = tb.text_frame.paragraphs[0]
    p.alignment = PP_ALIGN.RIGHT
    r = etree.SubElement(
        p._p, qn("a:fld"), id="{B6F15528-21DE-4FAA-801E-634DDDAF4B2B}", type="slidenum"
    )
    rpr = etree.SubElement(r, qn("a:rPr"), lang="en-US", sz="1100")
    fill = etree.SubElement(rpr, qn("a:solidFill"))
    etree.SubElement(fill, qn("a:srgbClr"), val="AFC0D3" if dark else "5B6B7F")
    t = etree.SubElement(r, qn("a:t"))
    t.text = "#"


def new(prs, layout, title=None, section=None, notes=(), dark=False, left=False):
    s = prs.slides.add_slide(layout)
    if title is not None:
        ph = next(iter(s.placeholders))
        ph.text = title
        if left:  # no badge: move the title to the left margin (set the full box, else top becomes 0)
            ph.left, ph.top, ph.width, ph.height = I(0.6), I(0.45), I(12.1), I(0.8)
    if section is not None:
        badge(s, section)
    if layout.name != "DARK_TITLE":
        slide_number(s, dark)
    if notes:
        s.notes_slide.notes_text_frame.text = "\n".join(f"- {n}" for n in notes)
        NOTES.append((title or "Title", list(notes)))
    return s


def video_frame(slide, x, y, w, h, label, dark=False):
    fill = RGBColor(0x22, 0x36, 0x4F) if dark else LIGHT
    fr = box(slide, x, y, w, h, fill=fill, line=ORANGE, dash=True, lw=2.0, radius=0.04)
    fr.name = f"VIDEO PLACEHOLDER: {label} (delete after Insert > Video)"
    tri = slide.shapes.add_shape(
        MSO_SHAPE.ISOSCELES_TRIANGLE,
        I(x + w / 2 - 0.45),
        I(y + h / 2 - 0.75),
        I(0.9),
        I(0.9),
    )
    tri.rotation = 90
    tri.fill.solid()
    tri.fill.fore_color.rgb = ORANGE
    tri.line.fill.background()
    text(
        slide,
        f"Insert video: {label}",
        x,
        y + h / 2 + 0.35,
        w,
        0.4,
        size=16,
        color=WHITE if dark else SLATE,
        align=PP_ALIGN.CENTER,
    )


def caption(slide, s, x, y, w, color=SLATE, size=14, bold=True, align=PP_ALIGN.CENTER):
    return text(slide, s, x, y, w, 0.35, size=size, color=color, bold=bold, align=align)


def chip(slide, s, x, y, w, fill=TEAL, color=WHITE, size=13, h=0.38):
    return box(
        slide, x, y, w, h, fill=fill, s=s, size=size, color=color, bold=True, radius=0.5
    )


def set_footer(prs):
    for layout in prs.slide_layouts:
        for sh in layout.shapes:
            if sh.has_text_frame and "Preliminary Design Review" in sh.text_frame.text:
                runs = [r for p in sh.text_frame.paragraphs for r in p.runs]
                runs[0].text = FOOTER
                for r in runs[1:]:
                    r.text = ""


def clear_slides(prs):
    ids = prs.slides._sldIdLst
    for sld in list(ids):
        prs.part.drop_rel(sld.rId)
        ids.remove(sld)


# ---------------------------------------------------------------- slides
def s_title(prs, L):
    s = new(
        prs,
        L["DARK_TITLE"],
        notes=[
            "Who we are; the project in one line: a 1:10 RC car that we turn into an autonomous robot.",
            "The picture is our own CAD: printed frame (orange/blue) on a Tamiya TT-02 chassis, power board, Pi 5, LiDAR.",
            "Today: the parts, the circuit board, the frame, and the software (ROS 2).",
        ],
    )
    next(iter(s.placeholders)).text = "Autonomous RC Car"
    list(s.placeholders)[1].text = "[Team]\n[Names]  ·  [Course]  ·  [Date]"
    text(
        s,
        "A 1:10 car that drives itself, built on ROS 2",
        0.6,
        5.2,
        6.4,
        0.5,
        size=18,
        color=ORANGE,
        italic=True,
    )
    picture(s, IMG / "cad_system_iso.png", 6.7, 0.7, 6.3, 6.1)


def s_hardware(prs, L):
    s = new(
        prs,
        L["CONTENT"],
        "Hardware at a Glance",
        1,
        notes=[
            "Base: Tamiya TT-02 1:10 touring chassis with its brushed motor; we add a THW-1060 ESC and a DS3225MG steering servo.",
            "Two computers: Raspberry Pi 5 (high level) and ESP32-S3 (real time). Next slide explains why two.",
            "Sensors: Slamtec Mapper (360° LiDAR), Garmin LIDAR-Lite v4 (one forward beam), Pi Camera Module 3 (planned).",
            "Pololu D36V50F5 5 V regulators feed the electronics from the 2S LiPo (7.4 V).",
        ],
    )
    box(s, 0.6, 1.55, 4.6, 4.95, fill=LIGHT)
    picture(s, WEB / "tt02.jpg", 0.75, 1.75, 4.3, 4.0)
    caption(s, "Tamiya TT-02 chassis", 0.6, 5.85, 4.6, color=INK)
    tiles = [
        ("pi5.jpg", "Raspberry Pi 5"),
        ("esp32s3_devkitc.png", "ESP32-S3"),
        ("../web_mapper.jpg", "Slamtec Mapper LiDAR"),
        ("lidarlite_v4.jpg", "LIDAR-Lite v4"),
        ("picam3.jpg", "Pi Camera Module 3"),
        ("pololu_d36v50f5.jpg", "Pololu 5 V regulator"),
    ]
    for k, (f, label) in enumerate(tiles):
        cx, cy = 5.5 + (k % 3) * 2.45, 1.55 + (k // 3) * 2.55
        box(s, cx, cy, 2.25, 2.35, fill=WHITE, line=MID, lw=1.0)
        picture(s, WEB / f, cx + 0.15, cy + 0.12, 1.95, 1.65)
        caption(s, label, cx, cy + 1.88, 2.25, color=INK, size=13)


def s_two_computers(prs, L):
    s = new(
        prs,
        L["CONTENT"],
        "Two Computers",
        1,
        notes=[
            "Pi 5 = the 'brain': Linux, ROS 2 Jazzy in Docker; maps, plans, talks to the LiDAR over Wi-Fi.",
            "ESP32-S3 = the 'spinal cord': a microcontroller with a real-time OS; its control loop updates the PWM outputs 100 times per second.",
            "Failsafe lives on the ESP32: no command for 300 ms -> it disarms the motor, even if the Pi crashes.",
            "Industry does the same split: a computer for planning, microcontrollers (ECUs) for motors and safety.",
            "They talk over one USB cable (115200 baud) with micro-ROS, so the ESP32 looks like a normal ROS 2 node.",
        ],
    )
    picture(s, WEB / "pi5.jpg", 0.8, 1.6, 4.6, 3.3)
    picture(s, WEB / "esp32s3_devkitc.png", 8.0, 1.6, 4.6, 3.3)
    caption(s, "Raspberry Pi 5", 0.8, 5.0, 4.6, color=INK, size=20)
    caption(s, "ESP32-S3", 8.0, 5.0, 4.6, color=INK, size=20)
    for k, c in enumerate(["ROS 2 Jazzy", "Docker", "plans"]):
        chip(s, c, 0.95 + k * 1.5, 5.55, 1.35, fill=ORANGE if k == 0 else TEAL)
    for k, c in enumerate(["FreeRTOS", "micro-ROS", "PWM + failsafe"]):
        chip(s, c, 8.15 + k * 1.5, 5.55, 1.4, fill=TEAL)
    arrow(s, 5.7, 3.25, 7.7, 3.25, color=ORANGE, w=4, head=True, tail=True)
    caption(s, "USB serial", 5.4, 2.65, 2.6, color=ORANGE, size=16)
    caption(s, "micro-ROS", 5.4, 3.45, 2.6, color=SLATE, size=14, bold=False)


def scan_icon(s, cx, cy, r):
    import math

    box(
        s,
        cx - r,
        cy - r,
        2 * r,
        2 * r,
        fill=None,
        line=TEAL,
        shape=MSO_SHAPE.OVAL,
        dash=True,
        lw=1.25,
    )
    for k in range(12):
        a = 2 * math.pi * k / 12
        arrow(
            s,
            cx,
            cy,
            cx + r * 0.92 * math.cos(a),
            cy + r * 0.92 * math.sin(a),
            color=TEAL,
            w=1.25,
            head=False,
        )
    box(s, cx - 0.09, cy - 0.09, 0.18, 0.18, fill=NAVY, shape=MSO_SHAPE.OVAL)


def s_sensors(prs, L):
    s = new(
        prs,
        L["CONTENT"],
        "Sensors",
        1,
        notes=[
            "LiDAR (Slamtec Mapper): spins a laser, 360° ring of distances, 0.15 to 40 m, 10 scans/s; also builds a map.",
            "Rangefinder (Garmin LIDAR-Lite v4): one infrared beam straight ahead, 5 cm to 10 m, read by the ESP32 over I2C at 50 Hz.",
            "Camera (Pi Camera Module 3): planned, for object detection.",
            "Self-driving cars use the same three families (LiDAR, ranging, cameras) and fuse them.",
        ],
    )
    cols = [
        ("../web_mapper.jpg", "LiDAR", "360°  ·  40 m"),
        ("lidarlite_v4.jpg", "Rangefinder", "1 beam  ·  10 m"),
        ("picam3.jpg", "Camera", "planned"),
    ]
    for k, (f, name, spec) in enumerate(cols):
        x = 0.7 + k * 4.1
        picture(s, WEB / f, x, 1.5, 3.7, 2.6)
        caption(s, name, x, 4.2, 3.7, color=INK, size=22)
        caption(s, spec, x, 4.65, 3.7, color=SLATE, size=16, bold=False)
    scan_icon(s, 2.55, 5.75, 0.55)
    # single beam
    box(s, 4.85, 5.6, 0.35, 0.3, fill=NAVY)
    arrow(s, 5.25, 5.75, 8.0, 5.75, color=RED, w=3)
    # camera field of view
    box(s, 9.0, 5.6, 0.35, 0.3, fill=NAVY)
    poly(
        s,
        [(9.4, 5.75), (11.9, 5.25), (11.9, 6.25), (9.4, 5.75)],
        color=YELLOW,
        w=1.5,
        fill=RGBColor(0xFB, 0xEE, 0xC4),
    )


def s_pwm(prs, L):
    s = new(
        prs,
        L["CONTENT"],
        "PWM Signals",
        1,
        notes=[
            "How a microcontroller 'talks' to a servo or ESC: one wire, a pulse every 20 ms (50 Hz).",
            "Only the pulse WIDTH matters: 1.5 ms = center / stop. Wider or narrower = turn or drive.",
            "Our numbers (tuning.toml): steering 1.2 ms full left, 1.5 ms center, 1.8 ms full right; ESC 1.0 reverse, 1.5 stop, 2.0 forward.",
            "The ESP32 LEDC hardware makes the pulses with 14-bit resolution (about 1.2 µs steps), no CPU load.",
            "Prop: show the real servo and ESC here.",
        ],
    )
    x0, scale = 1.9, 0.30  # inches per ms
    rows = [
        (1.0, "1.0 ms", "left", "reverse"),
        (1.5, "1.5 ms", "center", "stop"),
        (2.0, "2.0 ms", "right", "forward"),
    ]
    hi, lo = 0.0, 0.62
    text(s, "pulse", 0.6, 1.55, 1.2, 0.3, size=14, color=SLATE, bold=True)
    text(
        s,
        "servo",
        9.55,
        1.55,
        1.4,
        0.3,
        size=14,
        color=SLATE,
        bold=True,
        align=PP_ALIGN.CENTER,
    )
    text(
        s,
        "ESC",
        11.15,
        1.55,
        1.4,
        0.3,
        size=14,
        color=SLATE,
        bold=True,
        align=PP_ALIGN.CENTER,
    )
    for k, (ms, lab, servo, esc) in enumerate(rows):
        y = 2.05 + k * 1.15
        pts = [(x0 - 0.3, y + lo)]
        for period in range(2):
            t0 = x0 + period * 20 * scale * 0.55
            pts += [
                (t0, y + lo),
                (t0, y + hi),
                (t0 + ms * scale * 1.6, y + hi),
                (t0 + ms * scale * 1.6, y + lo),
            ]
        pts.append((x0 + 2 * 20 * scale * 0.55 - 0.2, y + lo))
        poly(s, pts, color=ORANGE if ms == 1.5 else TEAL, w=3.5)
        text(s, lab, 0.6, y + 0.12, 1.2, 0.4, size=20, color=INK, bold=True)
        chip(s, servo, 9.6, y + 0.12, 1.3, fill=NAVY, size=14)
        chip(s, esc, 11.2, y + 0.12, 1.3, fill=SLATE, size=14)
    # period bracket
    yb = 5.65
    p1, p2 = x0, x0 + 20 * scale * 0.55
    arrow(s, p1, yb, p2, yb, color=SLATE, w=1.5, head=True, tail=True)
    caption(s, "20 ms  (50 Hz)", p1, yb + 0.08, p2 - p1, size=14)
    # signal path
    chip(s, "ESP32  GPIO4", 0.6, 6.2, 1.9, fill=TEAL, size=13)
    arrow(s, 2.55, 6.39, 3.25, 6.39, color=TEAL, w=2)
    chip(s, "steering servo", 3.3, 6.2, 1.9, fill=NAVY, size=13)
    chip(s, "ESP32  GPIO5", 5.9, 6.2, 1.9, fill=TEAL, size=13)
    arrow(s, 7.85, 6.39, 8.55, 6.39, color=TEAL, w=2)
    chip(s, "ESC  ->  motor", 8.6, 6.2, 1.9, fill=SLATE, size=13)


def s_power(prs, L):
    s = new(
        prs,
        L["CONTENT"],
        "Power Architecture",
        1,
        notes=[
            "One 2S LiPo battery (6.0 to 8.4 V) feeds everything; a 15 A blade fuse (F1) protects the board.",
            "Regulators turn the battery voltage into steady 5 V: U1 only for the Pi 5 + ESP32, U2 for the sensors, U3 = 3.3 V for small sensors.",
            "Why separate rails: a sensor spike must not reset the computer. All rails share one ground.",
            "The motor current (up to 20 A) never goes through our board: the ESC has its own battery leads and a 6 V BEC for the servo.",
            "Rule: the ESP32 sends signals only; it powers nothing.",
        ],
    )
    red = RED
    box(
        s,
        0.6,
        3.15,
        1.9,
        1.0,
        fill=NAVY,
        s="2S LiPo\n7.4 V",
        size=16,
        color=WHITE,
        bold=True,
    )
    box(
        s,
        3.0,
        3.25,
        1.4,
        0.8,
        fill=WHITE,
        line=red,
        s="Fuse F1\n15 A",
        size=14,
        bold=True,
    )
    arrow(s, 2.5, 3.65, 3.0, 3.65, color=red, w=3)
    rails = [
        ("U1  5 V CPU", "Pi 5  +  ESP32", 1.65),
        ("U2  5 V sensors", "LiDAR  +  rangefinder", 2.95),
        ("U3  3.3 V", "IMU  +  encoder (planned)", 4.25),
    ]
    bx = 5.3
    arrow(s, 4.4, 3.65, 4.85, 3.65, color=red, w=3, head=False)
    arrow(s, 4.85, 2.05, 4.85, 3.65, color=red, w=3, head=False)
    arrow(s, 4.85, 2.05, bx, 2.05, color=red, w=3)
    arrow(s, 4.85, 3.35, bx, 3.35, color=red, w=3)
    for k, (reg, load, y) in enumerate(rails):
        box(
            s,
            bx,
            y,
            2.6,
            0.8,
            fill=ORANGE if k < 2 else YELLOW,
            s=reg,
            size=15,
            color=WHITE if k < 2 else INK,
            bold=True,
        )
        box(s, bx + 3.2, y, 2.9, 0.8, fill=LIGHT, s=load, size=14)
        arrow(s, bx + 2.6, y + 0.4, bx + 3.2, y + 0.4, color=red, w=2.5)
    arrow(s, bx + 1.3, 3.75, bx + 1.3, 4.25, color=red, w=2.5)
    # ESC path, off board
    box(
        s,
        0.6,
        5.35,
        1.9,
        0.8,
        fill=WHITE,
        line=SLATE,
        dash=True,
        s="ESC",
        size=15,
        bold=True,
    )
    box(s, 3.0, 5.35, 2.0, 0.8, fill=LIGHT, s="motor", size=14)
    box(s, 5.3, 5.35, 2.6, 0.8, fill=LIGHT, s="servo  (6 V BEC)", size=14)
    arrow(s, 1.55, 4.15, 1.55, 5.35, color=red, w=3)
    arrow(s, 2.5, 5.75, 3.0, 5.75, color=red, w=2.5)
    arrow(s, 5.0, 5.75, 5.3, 5.75, color=red, w=2.5)
    picture(s, WEB / "pololu_d36v50f5.jpg", 11.55, 4.3, 1.2, 1.2)
    caption(s, "Pololu D36V50F5", 10.9, 5.6, 2.4, size=12, bold=False)
    # legend
    arrow(s, 8.6, 5.9, 9.2, 5.9, color=red, w=2.5, head=False)
    text(s, "power", 9.3, 5.75, 1.0, 0.3, size=12, color=SLATE)
    box(s, 8.6, 6.15, 0.6, 0.3, fill=WHITE, line=SLATE, dash=True)
    text(s, "off board", 9.3, 6.15, 1.2, 0.3, size=12, color=SLATE)


def kicad(s):
    picture(s, IMG / "kicad_logo.png", 11.35, 0.55, 1.4, 0.6, align="right")


def s_schematic(prs, L):
    s = new(
        prs,
        L["CONTENT"],
        "Schematic",
        2,
        notes=[
            "Drawn in KiCad, a free, open-source PCB tool; CERN engineers helped develop it, and many companies use it.",
            "A schematic is the circuit as symbols: here the battery input (A), ESC and servo signals (B), compute 5 V (C).",
            "Every wire has a net name (VBAT, +5V_CPU, I2C_SDA...). The board layout must match these nets: KiCad checks it (ERC/DRC).",
            "The ESP32 gets only signals through J5: throttle on GPIO5, steering on GPIO4, I2C on GPIO8/9.",
        ],
    )
    kicad(s)
    picture(s, IMG / "pcb_schematic_zoom.png", 0.6, 1.45, 12.1, 5.3)


def s_board(prs, L):
    s = new(
        prs,
        L["CONTENT"],
        "Power Board",
        2,
        notes=[
            "3D view from KiCad: the two green squares are the Pololu 5 V modules; blue cans = capacitors; green blocks = screw terminals.",
            "rev1 (small picture) used JST plug connectors; rev3 is changed for our lab mill: solder-wire pads and lab drill sizes.",
            "Right: the bottom copper. The mill cuts the outline of every trace out of a copper-clad plate.",
            "Wide traces carry battery current; thin ones are signals.",
        ],
    )
    kicad(s)
    picture(s, IMG / "pcb_rev3_iso.png", 0.6, 1.45, 7.4, 4.95)
    caption(s, "rev3  (lab mill)", 0.6, 6.42, 7.4, color=INK, size=14)
    picture(s, IMG / "pcb_rev3_bottom.png", 8.3, 1.45, 2.2, 4.95)
    caption(s, "bottom copper", 8.05, 6.42, 2.7, size=13)
    box(s, 10.8, 3.6, 1.95, 2.8, fill=LIGHT)
    picture(s, IMG / "pcb_rev1_iso.png", 10.85, 3.7, 1.85, 2.3)
    caption(s, "rev1", 10.8, 6.0, 1.95, size=13)


def s_milling(prs, L):
    s = new(
        prs,
        L["CONTENT"],
        "PCB Milling",
        2,
        notes=[
            "Instead of ordering the board, we mill it in the lab on a Makera Carvera desktop CNC.",
            "Steps: KiCad -> export copper outlines and drill file -> Fusion 360 CAM makes toolpaths -> the Carvera cuts.",
            "Subtractive manufacturing: a 0.2 mm engraving bit removes copper around each trace; then drills make the holes.",
            "Video: [describe what the clip shows].",
        ],
    )
    video_frame(s, 0.6, 1.45, 8.9, 5.0, "PCB milling")
    carvera = WEB / "carvera.jpg"
    if carvera.exists():
        picture(s, carvera, 9.85, 1.45, 2.9, 1.9)
    else:
        box(
            s,
            9.85,
            1.45,
            2.9,
            1.9,
            fill=LIGHT,
            line=MID,
            s="[Makera Carvera photo]",
            size=13,
            color=SLATE,
        )
    caption(s, "Makera Carvera", 9.85, 3.45, 2.9, color=INK, size=16)
    caption(s, "desktop CNC mill", 9.85, 3.8, 2.9, size=13, bold=False)
    for k, step in enumerate(["KiCad", "Fusion 360 CAM", "Carvera"]):
        y = 4.45 + k * 0.7
        chip(s, step, 10.15, y, 2.3, fill=ORANGE if k == 2 else TEAL, size=13)
        if k < 2:
            arrow(s, 11.3, y + 0.38, 11.3, y + 0.7, color=SLATE, w=1.5)


def s_toolpaths(prs, L):
    s = new(
        prs,
        L["CONTENT"],
        "Toolpaths",
        2,
        notes=[
            "These are the real toolpaths from the lab's Fusion 360 CAM file for our board, decoded and plotted by us.",
            "Blue lines = where the engraving bit cuts around traces (isolation). Red dots = drilled holes, orange = bored holes.",
            "The board is cut from both sides: the plate is flipped on two dowel pins, so the second side lines up.",
            "This CAM file is from a first run that failed (finding F-005 in our milling log); the log tracks the cause and the fixes.",
        ],
    )
    picture(s, IMG / "cam_toolpath_fcu.png", 0.6, 2.0, 6.0, 3.3)
    picture(s, IMG / "cam_toolpath_bcu.png", 6.75, 2.0, 6.0, 3.3)
    caption(s, "top side  +  drills", 0.6, 5.45, 6.0, color=INK, size=16)
    caption(s, "bottom side  (flipped)", 6.75, 5.45, 6.0, color=INK, size=16)


def s_frame(prs, L):
    s = new(
        prs,
        L["CONTENT"],
        "Frame",
        3,
        notes=[
            "3D-printed frame that holds the electronics on the TT-02: a deck (orange) on two anchors (blue).",
            "Designed as Python code (build123d), not by mouse: every size comes from a parameter file, and tests check fit and walls.",
            "Same idea as KiCad for the board: the design is text, so it is versioned in git and reviewed like code.",
            "Wing nuts: the frame comes off without tools, and the battery swap needs no screwdriver.",
        ],
    )
    picture(s, IMG / "cad_frame_iso.png", 0.6, 1.4, 12.1, 4.9)
    chip(s, "code-CAD: build123d (Python)", 0.6, 6.35, 3.6, fill=NAVY, size=13)
    chip(s, "3D printed", 4.4, 6.35, 1.7, fill=TEAL, size=13)


def s_frame_details(prs, L):
    s = new(
        prs,
        L["CONTENT"],
        "Frame Details",
        3,
        notes=[
            "Exploded view: deck, anchors, studs and wing nuts; the anchors bolt to the chassis posts.",
            "Rangefinder seat: the sensor slides into a pocket and a printed latch holds it (green).",
            "Top view: space for the Pi 5 (left), LiDAR (center) and power board (bottom).",
        ],
    )
    imgs = [
        ("cad_frame_exploded.png", "exploded"),
        ("cad_rangefinder_seat.png", "rangefinder seat"),
        ("cad_system_top.png", "top view"),
    ]
    for k, (f, lab) in enumerate(imgs):
        x = 0.6 + k * 4.1
        box(s, x, 1.5, 3.9, 4.6, fill=LIGHT)
        picture(s, IMG / f, x + 0.15, 1.65, 3.6, 4.3)
        caption(s, lab, x, 6.2, 3.9, color=INK, size=16)


def s_system(prs, L):
    s = new(
        prs,
        L["CONTENT"],
        "Full System",
        3,
        notes=[
            "Everything together on a staged chassis: wheels, battery and motor are simple stand-in shapes.",
            "Dark box = LiDAR, light green = Pi 5 envelope, dark green = our power board (from the KiCad 3D export).",
            "The model checks clearances automatically, for example that the battery can lift out.",
        ],
    )
    picture(s, IMG / "cad_system_iso.png", 0.6, 1.4, 7.6, 5.2)
    picture(s, IMG / "cad_system_rear.png", 8.4, 1.6, 4.4, 4.8)


def node(s, x, y, w, label, fill=NAVY, h=0.7, size=15):
    return box(
        s,
        x,
        y,
        w,
        h,
        fill=fill,
        s=label,
        size=size,
        color=WHITE,
        bold=True,
        shape=MSO_SHAPE.OVAL,
    )


def topic(s, x, y, w, label, h=0.48, size=13):
    return box(
        s,
        x,
        y,
        w,
        h,
        fill=WHITE,
        line=TEAL,
        lw=1.75,
        s=label,
        size=size,
        color=TEAL,
        bold=True,
        radius=0.2,
    )


def s_ros_intro(prs, L):
    s = new(
        prs,
        L["CONTENT"],
        "What Is ROS 2?",
        4,
        notes=[
            "ROS 2 = Robot Operating System: not an OS, but a framework that lets many small programs (nodes) work together.",
            "Nodes talk by publishing messages on named topics; any node can subscribe. Like a group chat per data type.",
            "Services = request and reply (for example 'arm the car'). Under the hood: DDS, an industrial messaging standard.",
            "Why it matters: you reuse drivers and tools instead of writing them; the same code runs on the car and in simulation.",
            "Used in industry and research: Nav2 (mobile robot navigation), MoveIt 2 (robot arms), Autoware (self-driving cars).",
        ],
    )
    picture(s, IMG / "ros_logo.png", 10.85, 0.6, 1.9, 0.5, align="right")
    node(s, 0.6, 2.2, 2.3, "camera node")
    node(s, 0.6, 3.6, 2.3, "LiDAR node")
    topic(s, 3.45, 2.31, 1.6, "/image")
    topic(s, 3.45, 3.71, 1.6, "/scan")
    node(s, 5.75, 2.9, 2.3, "planner node", fill=ORANGE)
    topic(s, 8.6, 3.01, 1.4, "/drive")
    node(s, 10.5, 2.9, 2.2, "motor node")
    arrow(s, 2.9, 2.55, 3.45, 2.55, color=TEAL)
    arrow(s, 2.9, 3.95, 3.45, 3.95, color=TEAL)
    arrow(s, 5.05, 2.55, 5.95, 3.08, color=TEAL)
    arrow(s, 5.05, 3.95, 5.95, 3.42, color=TEAL)
    arrow(s, 8.05, 3.25, 8.6, 3.25, color=TEAL)
    arrow(s, 10.0, 3.25, 10.5, 3.25, color=TEAL)
    caption(s, "node  =  program", 0.6, 4.45, 2.3, size=13, bold=False)
    caption(s, "topic  =  named channel", 3.0, 4.45, 2.5, size=13, bold=False)
    # industry users
    text(s, "used by", 0.6, 5.3, 1.6, 0.4, size=14, color=SLATE, bold=True)
    picture(s, WEB / "nav2_logo.png", 2.2, 5.0, 2.6, 1.3)
    picture(s, WEB / "moveit_logo.png", 5.3, 5.0, 2.8, 1.3)
    picture(s, IMG / "autoware_logo.png", 8.7, 5.0, 1.1, 1.2)
    text(s, "Autoware", 9.9, 5.35, 2.0, 0.5, size=22, color=INK, bold=True)


def s_stack(prs, L):
    s = new(
        prs,
        L["CONTENT"],
        "Software Stack",
        4,
        notes=[
            "Left: the Raspberry Pi 5. Everything runs in Docker containers, so the car and a laptop run the identical setup.",
            "Inside: ROS 2 Jazzy with our nodes: supervisor (safety gate), mcu_bridge (settings to the ESP32), mapper_driver (LiDAR), teleop (keyboard driving), robot_state_publisher (robot geometry).",
            "Right: the ESP32 runs FreeRTOS tasks: controlTask at 100 Hz (PWM + failsafe) and rangefinderTask (I2C).",
            "micro-ROS connects the two: a client on the ESP32, an agent container on the Pi, one USB serial link.",
            "The same ROS 2 nodes run unchanged in our simulator (racecar-sim).",
        ],
    )
    # Pi column
    box(s, 0.6, 1.45, 7.9, 5.1, fill=LIGHT, line=MID, lw=1.0, radius=0.04)
    text(s, "Raspberry Pi 5", 0.85, 1.55, 4.0, 0.4, size=18, color=INK, bold=True)
    box(s, 0.85, 2.05, 7.4, 4.25, fill=WHITE, line=TEAL, lw=1.5, radius=0.04)
    picture(s, IMG / "docker_logo.png", 6.6, 2.15, 1.5, 0.4, align="right")
    text(s, "Docker", 1.05, 2.15, 2.0, 0.35, size=14, color=TEAL, bold=True)
    box(s, 1.05, 2.65, 7.0, 2.65, fill=ORANGE, radius=0.05)
    text(s, "ROS 2 Jazzy", 1.3, 2.75, 4.0, 0.5, size=24, color=WHITE, bold=True)
    picture(s, WEB / "ros2_jazzy.png", 6.55, 2.72, 1.35, 0.75, align="right")
    names = [
        "supervisor",
        "mcu_bridge",
        "mapper_driver",
        "teleop",
        "robot_state_publisher",
    ]
    for k, n in enumerate(names):
        w = 2.15 if n != "robot_state_publisher" else 3.0
        x = 1.3 + (k % 3) * 2.25
        y = 3.5 + (k // 3) * 0.75
        box(
            s, x, y, w, 0.55, fill=WHITE, s=n, size=13, color=INK, bold=True, radius=0.3
        )
    box(
        s,
        1.05,
        5.5,
        3.4,
        0.6,
        fill=NAVY,
        s="micro-ROS agent",
        size=14,
        color=WHITE,
        bold=True,
    )
    box(
        s,
        4.65,
        5.5,
        3.4,
        0.6,
        fill=SLATE,
        s="DDS  (messaging)",
        size=14,
        color=WHITE,
        bold=True,
    )
    # ESP32 column
    box(s, 9.35, 1.45, 3.4, 5.1, fill=LIGHT, line=MID, lw=1.0, radius=0.04)
    text(s, "ESP32-S3", 9.6, 1.55, 3.0, 0.4, size=18, color=INK, bold=True)
    picture(s, WEB / "freertos_logo.png", 9.6, 2.05, 2.9, 0.6, align="left")
    box(
        s, 9.6, 2.85, 2.9, 0.65, fill=WHITE, s="controlTask  100 Hz", size=13, bold=True
    )
    box(s, 9.6, 3.65, 2.9, 0.65, fill=WHITE, s="rangefinderTask", size=13, bold=True)
    box(
        s,
        9.6,
        5.5,
        2.9,
        0.6,
        fill=NAVY,
        s="micro-ROS client",
        size=14,
        color=WHITE,
        bold=True,
    )
    picture(s, WEB / "microros_logo.png", 9.6, 4.45, 2.9, 0.85)
    arrow(s, 4.45, 5.8, 4.65, 5.8, color=SLATE, w=1.5, head=False)
    arrow(s, 8.05, 6.35, 9.6, 6.35, color=ORANGE, w=3, head=True, tail=True)
    arrow(s, 2.75, 6.1, 2.75, 6.35, color=ORANGE, w=3, head=False)
    arrow(s, 2.75, 6.35, 8.1, 6.35, color=ORANGE, w=3, head=False)
    arrow(s, 11.05, 6.1, 11.05, 6.35, color=ORANGE, w=3, head=False)
    arrow(s, 9.55, 6.35, 11.05, 6.35, color=ORANGE, w=3, head=False)
    caption(s, "USB serial", 7.3, 6.42, 2.6, color=ORANGE, size=13)


def s_graph(prs, L):
    s = new(
        prs,
        L["CONTENT"],
        "ROS 2 Graph",
        4,
        notes=[
            "Ovals = nodes, boxes = topics. This is the graph running on the car today.",
            "teleop (keyboard) publishes commands; the supervisor is the ONLY node allowed to publish /rccar/mcu/drive.",
            "The supervisor latches a stop on brake, disarm or an ESP32 failsafe; arming needs a neutral stick first.",
            "The ESP32 is a node too (through micro-ROS): it subscribes to drive commands, publishes telemetry and the rangefinder.",
            "mapper_driver turns the Slamtec LiDAR into standard ROS messages, so any ROS 2 tool can use them.",
        ],
    )
    node(s, 0.6, 1.75, 1.9, "teleop")
    topic(s, 2.95, 1.86, 2.3, "/rccar/cmd/admin")
    node(s, 5.7, 1.75, 2.1, "supervisor", fill=ORANGE)
    topic(s, 8.25, 1.86, 2.3, "/rccar/mcu/drive")
    node(s, 10.95, 1.65, 1.8, "ESP32", fill=TEAL, h=0.9)
    arrow(s, 2.5, 2.1, 2.95, 2.1, color=TEAL)
    arrow(s, 5.25, 2.1, 5.7, 2.1, color=TEAL)
    arrow(s, 7.8, 2.1, 8.25, 2.1, color=TEAL)
    arrow(s, 10.55, 2.1, 10.95, 2.1, color=TEAL)
    topic(s, 8.25, 3.0, 2.55, "/rccar/mcu/telemetry")
    topic(s, 8.25, 3.7, 2.55, "/rccar/rangefinder/range")
    topic(s, 8.25, 4.4, 2.55, "/rccar/mcu/event")
    for y in (3.24, 3.94, 4.64):
        arrow(s, 11.85, y, 10.8, y, color=TEAL, head=True)
    arrow(s, 11.85, 2.55, 11.85, 4.64, color=TEAL, head=False)
    arrow(s, 8.25, 4.64, 6.75, 4.64, color=TEAL, head=False)
    arrow(s, 6.75, 4.64, 6.75, 2.45, color=TEAL)
    node(s, 10.75, 5.05, 2.0, "mcu_bridge", fill=NAVY, size=14)
    arrow(s, 12.5, 5.15, 12.5, 2.42, color=SLATE, dash=True, head=True, w=1.5)
    caption(s, "service", 10.75, 5.78, 2.0, size=11, bold=False)
    node(s, 0.6, 5.25, 2.4, "mapper_driver")
    for k, t in enumerate(
        ["/rccar/lidar/scan", "/rccar/mapper/pose", "/rccar/mapper/map"]
    ):
        y = 4.85 + k * 0.65
        topic(s, 3.45, y, 2.5, t)
        arrow(s, 3.0, 5.6, 3.45, y + 0.24, color=TEAL)
    node(s, 6.45, 5.3, 2.9, "robot_state_publisher", size=13, h=0.6)
    topic(s, 9.75, 5.36, 0.8, "/tf")
    arrow(s, 9.35, 5.6, 9.75, 5.6, color=TEAL)


def goal_tile(s, x, y, label, draw):
    box(s, x, y, 2.35, 2.3, fill=LIGHT)
    draw(x - 0.05, y + 0.1)
    caption(s, label, x, y + 1.75, 2.35, color=INK, size=13)


def s_next(prs, L):
    s = new(
        prs,
        L["CONTENT"],
        "Next: Simulation and Goals",
        5,
        notes=[
            "Next step: train and test in simulation first (racecar-sim). It replaces the ESP32 and the LiDAR with virtual devices; our ROS 2 nodes run unchanged.",
            "Same practice as the self-driving industry: most miles are driven in simulation before the real car.",
            "Goals: trajectory optimization (the fastest racing line), semantic SLAM (a map that knows what things are), obstacle avoidance.",
            "Also: sensor fusion (combine LiDAR, wheel speed and IMU) and object detection with the camera.",
        ],
    )
    box(s, 0.6, 1.5, 4.3, 4.9, fill=NAVY, radius=0.05)
    text(s, "Simulation", 0.85, 1.7, 3.8, 0.5, size=22, color=WHITE, bold=True)
    steps = [("racecar-sim", ORANGE), ("same ROS 2 nodes", TEAL), ("real car", GREEN)]
    for k, (lab, col) in enumerate(steps):
        y = 2.5 + k * 1.25
        box(s, 1.05, y, 3.4, 0.75, fill=col, s=lab, size=17, color=WHITE, bold=True)
        if k < 2:
            arrow(s, 2.75, y + 0.75, 2.75, y + 1.25, color=WHITE, w=2.5)

    def traj(x, y):
        poly(
            s,
            [
                (x + 0.35, y + 1.3),
                (x + 0.8, y + 0.45),
                (x + 1.3, y + 1.15),
                (x + 1.75, y + 0.35),
                (x + 2.2, y + 0.9),
            ],
            color=ORANGE,
            w=4,
        )

    def slam(x, y):
        for i in range(4):
            for j in range(3):
                f = (
                    TEAL
                    if (i, j) in ((0, 0), (1, 0), (3, 2))
                    else (YELLOW if (i, j) in ((2, 1),) else WHITE)
                )
                box(
                    s,
                    x + 0.55 + i * 0.37,
                    y + 0.3 + j * 0.37,
                    0.33,
                    0.33,
                    fill=f,
                    line=MID,
                    lw=0.75,
                    shape=MSO_SHAPE.RECTANGLE,
                )

    def avoid(x, y):
        box(s, x + 1.0, y + 0.85, 0.45, 0.45, fill=RED, shape=MSO_SHAPE.RECTANGLE)
        poly(
            s,
            [
                (x + 0.3, y + 1.1),
                (x + 0.7, y + 1.1),
                (x + 0.95, y + 0.4),
                (x + 1.5, y + 0.4),
                (x + 1.75, y + 1.1),
                (x + 2.15, y + 1.1),
            ],
            color=TEAL,
            w=3.5,
        )

    def fusion(x, y):
        for k, col in enumerate((TEAL, ORANGE, GREEN)):
            c = box(
                s,
                x + 0.55 + k * 0.45,
                y + 0.3,
                0.95,
                0.95,
                fill=col,
                shape=MSO_SHAPE.OVAL,
            )
            c.fill.fore_color.rgb = col
            _alpha(c, 55)

    def detect(x, y):
        box(
            s,
            x + 0.65,
            y + 0.3,
            1.25,
            1.0,
            fill=None,
            line=ORANGE,
            dash=True,
            lw=2.5,
            shape=MSO_SHAPE.RECTANGLE,
        )
        box(s, x + 0.95, y + 0.55, 0.65, 0.5, fill=NAVY, shape=MSO_SHAPE.RECTANGLE)

    tiles = [
        ("trajectory optimization", traj),
        ("semantic SLAM", slam),
        ("obstacle avoidance", avoid),
        ("sensor fusion", fusion),
        ("object detection", detect),
    ]
    for k, (lab, fn) in enumerate(tiles):
        x = 5.2 + (k % 3) * 2.55
        y = 1.5 + (k // 3) * 2.6
        goal_tile(s, x, y, lab, fn)


def _alpha(shape, pct):
    sf = shape.fill._xPr.find(qn("a:solidFill"))
    clr = sf[0]
    etree.SubElement(clr, qn("a:alpha"), val=str(pct * 1000))


def s_questions(prs, L):
    s = new(
        prs,
        L["DARK_CONTENT"],
        "Questions?",
        None,
        dark=True,
        left=True,
        notes=[
            "Leave this slide up during Q&A. The chips are topics we skipped; invite the audience to pick one.",
            "Safety supervisor: latch on brake/disarm/failsafe; ESP32 disarms after 300 ms without commands; the ESC switch is the hardware stop.",
            "Agent harness: we develop with AI coding agents under project rules, tests and review agents.",
        ],
    )
    picture(s, IMG / "cad_system_iso.png", 7.2, 1.3, 5.7, 5.3)
    text(s, "Ask about", 0.6, 1.55, 4.0, 0.5, size=18, color=ORANGE, bold=True)
    topics = [
        "safety supervisor + failsafe",
        "micro-ROS on the ESP32",
        "Docker",
        "agent harness",
        "power budget + fuses",
        "PCB milling process",
        "rangefinder mount design",
    ]
    for k, t in enumerate(topics):
        x = 0.6 + (k % 2) * 3.25
        y = 2.15 + (k // 2) * 0.75
        box(
            s,
            x,
            y,
            3.05,
            0.55,
            fill=RGBColor(0x22, 0x36, 0x4F),
            line=TEAL,
            lw=1.25,
            s=t,
            size=14,
            color=WHITE,
            bold=True,
            radius=0.5,
        )


def s_bench(prs, L):
    s = new(
        prs,
        L["DARK_CONTENT"],
        "Bench Test",
        None,
        dark=True,
        left=True,
        notes=[
            "Backup slide: show only if time allows.",
            "Video: [describe the bench test: teleop through the supervisor, steering sweep, failsafe check with the wheels off the ground].",
        ],
    )
    video_frame(s, 0.6, 1.45, 12.1, 5.25, "bench test", dark=True)


def write_notes(path: Path):
    lines = [
        "# Talking points: progress update (2026-12)",
        "",
        "The same bullets are in the speaker notes of `progress.pptx`. Facts: snapshot of 2026-12-08.",
        "",
    ]
    for k, (title, bullets) in enumerate(NOTES, 1):
        lines.append(f"## {k}. {title}")
        lines += [f"- {b}" for b in bullets]
        lines.append("")
    path.write_text("\n".join(lines))


def main():
    prs = Presentation(str(HERE / "template.pptx"))
    clear_slides(prs)
    set_footer(prs)
    L = {lay.name: lay for lay in prs.slide_layouts}
    for fn in (
        s_title,
        s_hardware,
        s_two_computers,
        s_sensors,
        s_pwm,
        s_power,
        s_schematic,
        s_board,
        s_milling,
        s_toolpaths,
        s_frame,
        s_frame_details,
        s_system,
        s_ros_intro,
        s_stack,
        s_graph,
        s_next,
        s_questions,
        s_bench,
    ):
        fn(prs, L)
    prs.save(str(HERE / "progress.pptx"))
    write_notes(HERE / "talking-points.md")
    print("wrote", HERE / "progress.pptx", len(prs.slides._sldIdLst), "slides")


if __name__ == "__main__":
    main()
