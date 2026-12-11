#!/usr/bin/env python3
"""One Image: The Fridge at 3 A.M.

Draws a single 1024x1024 PNG with PIL: inside a dark fridge, a cake slice
with a bite missing wears sunglasses and holds its hands up innocently
while the other leftovers interrogate it. Original scene, drawn in code.
"""
import os
from PIL import Image, ImageDraw, ImageFont, ImageFilter

S = 2  # supersample factor, downscaled at the end for smooth edges
W = H = 1024 * S


def sc(v):
    return int(v * S)


def box(x0, y0, x1, y1):
    return [sc(x0), sc(y0), sc(x1), sc(y1)]


def pts(coords):
    return [(sc(x), sc(y)) for x, y in coords]


def font(size):
    for path in (
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf",
    ):
        if os.path.exists(path):
            return ImageFont.truetype(path, sc(size))
    return ImageFont.load_default()


INK = (18, 32, 38)
TEAL_DARK = (5, 38, 48)
TEAL = (10, 63, 76)
TEAL_LIGHT = (23, 96, 110)
CREAM = (255, 241, 201)
PINK = (255, 107, 154)
PINK_DARK = (226, 72, 120)
BROWN = (146, 84, 42)


def limb(d, points, color, width=16):
    d.line(pts(points), fill=color, width=sc(width), joint="curve")
    for x, y in points:
        r = width / 2
        d.ellipse(box(x - r, y - r, x + r, y + r), fill=color)


def hand(d, x, y, color, flip=1):
    """Simple mitten hand with three finger bumps."""
    d.ellipse(box(x - 24, y - 24, x + 24, y + 24), fill=color, outline=INK, width=sc(5))
    for dx, dy in ((-18, -26), (0, -34), (18, -26)):
        d.line(pts([(x + dx * 0.5, y - 12), (x + dx * flip, y + dy)]),
               fill=color, width=sc(13))
        d.ellipse(box(x + dx * flip - 8, y + dy - 8, x + dx * flip + 8, y + dy + 8),
                  fill=color)


def eye(d, x, y, r=11, look=0):
    d.ellipse(box(x - r, y - r * 1.25, x + r, y + r * 1.25),
              fill=(255, 255, 255), outline=INK, width=sc(4))
    d.ellipse(box(x + look - 5, y - 6, x + look + 5, y + 6), fill=INK)


def draw_background(img):
    d = ImageDraw.Draw(img, "RGBA")
    d.rectangle([0, 0, W, H], fill=TEAL_DARK)
    # fridge interior
    d.rounded_rectangle(box(36, 30, 988, 994), radius=sc(46), fill=TEAL,
                        outline=(120, 205, 210), width=sc(10))
    d.rounded_rectangle(box(58, 52, 966, 972), radius=sc(36),
                        outline=(4, 26, 34, 160), width=sc(8))
    # warm pool of fridge light behind the cast
    glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    gd.ellipse(box(150, 90, 900, 820), fill=(255, 205, 110, 92))
    gd.ellipse(box(300, 200, 760, 760), fill=(255, 225, 150, 80))
    img.alpha_composite(glow.filter(ImageFilter.GaussianBlur(sc(70))))
    d = ImageDraw.Draw(img, "RGBA")
    # light cone from the bulb
    cone = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(cone).polygon(pts([(512, 92), (250, 760), (780, 760)]),
                                 fill=(255, 220, 140, 46))
    img.alpha_composite(cone.filter(ImageFilter.GaussianBlur(sc(46))))
    d = ImageDraw.Draw(img, "RGBA")
    # bulb
    d.ellipse(box(472, 58, 552, 138), fill=(255, 238, 170), outline=INK, width=sc(6))
    d.rectangle(box(492, 42, 532, 66), fill=(170, 190, 195), outline=INK, width=sc(5))
    for dx, dy in ((-70, 30), (70, 30), (-52, 74), (52, 74)):
        d.line(pts([(512 + dx * 0.75, 98 + dy * 0.75), (512 + dx, 98 + dy)]),
               fill=(255, 230, 150), width=sc(7))
    # top shelf silhouettes (quiet background jars)
    for x, w, h, c in ((96, 62, 110, (16, 84, 96)), (178, 48, 84, (14, 74, 88)),
                       (806, 54, 96, (16, 84, 96)), (880, 66, 122, (13, 70, 84))):
        d.rounded_rectangle(box(x, 300 - h, x + w, 300), radius=sc(12), fill=c)
        d.rectangle(box(x + 8, 300 - h - 16, x + w - 8, 300 - h + 2), fill=(10, 54, 66))
    d.rectangle(box(70, 298, 954, 316), fill=(150, 215, 218))
    d.rectangle(box(70, 316, 954, 326), fill=(6, 42, 52))
    # main shelf the cast stands on
    d.rectangle(box(62, 768, 962, 792), fill=(205, 240, 240))
    d.rectangle(box(62, 792, 962, 808), fill=(90, 160, 168))
    # dim lower shelf with bottle silhouettes
    for x, w, h in ((120, 58, 120), (205, 44, 92), (760, 52, 112), (845, 64, 132)):
        d.rounded_rectangle(box(x, 958 - h, x + w, 958), radius=sc(16), fill=(7, 46, 58))
    d.rectangle(box(70, 956, 954, 972), fill=(70, 130, 140))
    d.rounded_rectangle(box(330, 826, 700, 950), radius=sc(20),
                        fill=(12, 70, 84), outline=(90, 160, 168), width=sc(5))
    d.rounded_rectangle(box(452, 842, 578, 862), radius=sc(10), fill=(150, 215, 218))
    for cx in (400, 470, 545, 625):
        d.ellipse(box(cx - 42, 884, cx + 42, 942), fill=(18, 92, 78))
    # digital clock: 3:00
    d.rounded_rectangle(box(742, 76, 942, 168), radius=sc(24), fill=(4, 24, 30),
                        outline=(110, 220, 215), width=sc(6))
    d.text((sc(842), sc(122)), "3:00", font=font(62), anchor="mm",
           fill=(140, 255, 235))
    return d


def draw_flashlight_beam(img):
    beam = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    bd = ImageDraw.Draw(beam)
    bd.polygon(pts([(360, 550), (545, 430), (545, 680)]), fill=(255, 240, 170, 128))
    bd.ellipse(box(455, 440, 575, 665), fill=(255, 246, 200, 66))
    bd.line(pts([(362, 532), (545, 432)]), fill=(255, 248, 205, 190), width=sc(7))
    bd.line(pts([(362, 572), (545, 678)]), fill=(255, 248, 205, 150), width=sc(7))
    img.alpha_composite(beam.filter(ImageFilter.GaussianBlur(sc(7))))


def draw_milk(d):
    """Milk carton guard, left, holding the flashlight."""
    # feet
    d.ellipse(box(112, 748, 168, 776), fill=INK)
    d.ellipse(box(196, 748, 252, 776), fill=INK)
    # body
    d.rounded_rectangle(box(102, 392, 264, 764), radius=sc(18),
                        fill=(245, 250, 252), outline=INK, width=sc(8))
    # folded carton top
    d.polygon(pts([(102, 400), (183, 316), (264, 400)]),
              fill=(66, 150, 220), outline=INK, width=sc(8))
    d.line(pts([(183, 316), (183, 400)]), fill=INK, width=sc(6))
    d.rectangle(box(102, 560, 264, 660), fill=(66, 150, 220))
    d.ellipse(box(152, 578, 214, 640), fill=(245, 250, 252))
    d.ellipse(box(162, 590, 192, 616), fill=(40, 60, 80))
    d.ellipse(box(188, 614, 210, 634), fill=(40, 60, 80))
    # cow spot
    d.ellipse(box(196, 676, 248, 726), fill=(40, 60, 80))
    # stern guard face, looking at the cake
    eye(d, 150, 478, 13, look=5)
    eye(d, 216, 478, 13, look=5)
    d.line(pts([(130, 448), (168, 462)]), fill=INK, width=sc(9))
    d.line(pts([(236, 448), (198, 462)]), fill=INK, width=sc(9))
    d.line(pts([(160, 532), (208, 532)]), fill=INK, width=sc(8))
    # arm holding flashlight toward the cake
    limb(d, [(252, 606), (296, 572)], (245, 250, 252), 20)
    # flashlight
    hand(d, 288, 578, (245, 250, 252))
    d.polygon(pts([(284, 536), (348, 522), (348, 578), (284, 590)]),
              fill=(240, 180, 40), outline=INK, width=sc(6))
    d.ellipse(box(334, 518, 368, 582), fill=(255, 246, 190), outline=INK, width=sc(6))
    # other arm on hip
    limb(d, [(108, 600), (66, 660), (104, 700)], (245, 250, 252), 20)


def draw_pickle_jar(d):
    """Pickle jar juror, back-left, shocked."""
    d.ellipse(box(282, 750, 330, 774), fill=INK)
    d.ellipse(box(350, 750, 398, 774), fill=INK)
    d.rounded_rectangle(box(276, 520, 404, 766), radius=sc(30),
                        fill=(170, 225, 205), outline=INK, width=sc(8))
    # pickles inside
    for x in (302, 340, 374):
        d.rounded_rectangle(box(x - 17, 566, x + 17, 742), radius=sc(17),
                            fill=(74, 160, 74), outline=(38, 100, 48), width=sc(4))
        for y in (600, 648, 696):
            d.ellipse(box(x - 4, y - 4, x + 4, y + 4), fill=(150, 215, 130))
    d.rectangle(box(268, 488, 412, 532), fill=(214, 64, 64), outline=INK, width=sc(7))
    # shocked face over the glass
    eye(d, 316, 612, 12, look=4)
    eye(d, 366, 612, 12, look=4)
    d.ellipse(box(328, 652, 356, 690), fill=(90, 30, 30), outline=INK, width=sc(5))
    # hands pressed to cheeks
    limb(d, [(282, 690), (258, 646)], (170, 225, 205), 16)
    limb(d, [(398, 690), (422, 646)], (170, 225, 205), 16)
    hand(d, 256, 640, (170, 225, 205))
    hand(d, 424, 640, (170, 225, 205))


def draw_cake(d):
    """The suspect: big cake slice, bite missing, sunglasses, hands up."""
    # feet
    d.ellipse(box(448, 744, 522, 778), fill=INK)
    d.ellipse(box(548, 744, 622, 778), fill=INK)
    # arms raised first (behind body edges read fine drawn before body)
    limb(d, [(428, 560), (356, 452)], CREAM, 22)
    limb(d, [(646, 540), (724, 430)], CREAM, 22)
    hand(d, 348, 432, CREAM, flip=-1)
    hand(d, 732, 410, CREAM, flip=1)
    # body: layered slice, slightly trapezoidal
    d.polygon(pts([(404, 768), (428, 392), (646, 392), (672, 768)]),
              fill=CREAM, outline=INK, width=sc(9))
    # sponge / filling layers
    d.polygon(pts([(416, 768), (424, 640), (656, 640), (664, 768)]), fill=(255, 205, 120))
    d.polygon(pts([(424, 640), (428, 566), (650, 566), (656, 640)]), fill=PINK)
    d.polygon(pts([(428, 566), (432, 470), (644, 470), (650, 566)]), fill=(255, 226, 160))
    # redraw outline over layers
    d.line(pts([(404, 768), (428, 392), (646, 392), (672, 768), (404, 768)]),
           fill=INK, width=sc(9), joint="curve")
    # pink frosting cap with drips
    d.rectangle(box(422, 396, 652, 452), fill=PINK)
    for cx, r in ((452, 26), (512, 32), (572, 26), (626, 22)):
        d.ellipse(box(cx - r, 452 - r, cx + r, 452 + r), fill=PINK)
    d.line(pts([(422, 452), (422, 400), (652, 400)]), fill=INK, width=sc(7))
    # cherry on top
    d.line(pts([(492, 392), (516, 344)]), fill=(60, 130, 60), width=sc(8))
    d.ellipse(box(448, 356, 520, 428), fill=(220, 36, 60), outline=INK, width=sc(7))
    d.ellipse(box(466, 370, 492, 394), fill=(255, 150, 160))
    # THE BITE: scalloped chunk missing from the upper-right corner
    for cx, cy, r, a0, a1 in ((566, 398, 30, 0, 180), (612, 404, 34, 0, 190),
                               (650, 428, 32, 40, 250), (656, 472, 26, 90, 270)):
        d.ellipse(box(cx - r, cy - r, cx + r, cy + r), fill=(82, 107, 90))
        d.arc(box(cx - r, cy - r, cx + r, cy + r), start=a0, end=a1,
              fill=INK, width=sc(7))
    # crumbs stuck around the mouth and on the shelf
    for cx, cy, r in ((512, 612, 9), (556, 626, 7), (580, 600, 8),
                      (496, 636, 6), (470, 756, 8), (612, 758, 9), (540, 760, 6),
                      (470, 588, 7), (606, 622, 8), (586, 646, 6), (462, 626, 6)):
        d.ellipse(box(cx - r, cy - r, cx + r, cy + r), fill=BROWN)
    # sunglasses, tilted, cool-guy act
    d.line(pts([(428, 512), (472, 500)]), fill=INK, width=sc(12))
    d.line(pts([(646, 488), (606, 496)]), fill=INK, width=sc(12))
    d.rounded_rectangle(box(458, 486, 532, 548), radius=sc(20), fill=(16, 20, 28),
                        outline=INK, width=sc(6))
    d.rounded_rectangle(box(544, 480, 618, 542), radius=sc(20), fill=(16, 20, 28),
                        outline=INK, width=sc(6))
    d.line(pts([(532, 502), (544, 500)]), fill=INK, width=sc(12))
    d.line(pts([(472, 536), (500, 496)]), fill=(190, 225, 240), width=sc(9))
    d.line(pts([(558, 530), (586, 490)]), fill=(190, 225, 240), width=sc(9))
    # nervous guilty grin under the shades
    d.pieslice(box(492, 548, 592, 640), start=10, end=170, fill=(120, 40, 40),
               outline=INK, width=sc(7))
    d.rectangle(box(502, 578, 582, 598), fill=(255, 255, 255))
    for x in (522, 542, 562):
        d.line(pts([(x, 578), (x, 598)]), fill=INK, width=sc(4))
    # sweat drop: the act is not working
    d.polygon(pts([(676, 516), (654, 562), (698, 562)]), fill=(120, 205, 255),
              outline=INK, width=sc(5))
    d.ellipse(box(654, 546, 698, 590), fill=(120, 205, 255), outline=INK, width=sc(5))


def draw_cheese(d):
    """Cheese wedge prosecutor, right, pointing accusingly at the cake."""
    d.ellipse(box(716, 748, 776, 776), fill=INK)
    d.ellipse(box(816, 748, 876, 776), fill=INK)
    # wedge body: point toward the cake (left), tall rind on the right
    d.polygon(pts([(692, 700), (900, 470), (900, 768), (716, 768)]),
              fill=(255, 201, 40), outline=INK, width=sc(9))
    d.polygon(pts([(872, 500), (900, 470), (900, 768), (872, 768)]),
              fill=(240, 150, 30))
    d.line(pts([(692, 700), (900, 470), (900, 768), (716, 768), (692, 700)]),
           fill=INK, width=sc(9), joint="curve")
    # holes
    for cx, cy, r in ((812, 700, 30), (852, 612, 20), (776, 748, 16), (836, 560, 13)):
        d.ellipse(box(cx - r, cy - r, cx + r, cy + r), fill=(232, 164, 24),
                  outline=(190, 124, 16), width=sc(4))
    # furious face, glaring left at the cake
    eye(d, 786, 616, 13, look=-6)
    eye(d, 846, 600, 13, look=-6)
    d.line(pts([(762, 580), (806, 600)]), fill=INK, width=sc(10))
    d.line(pts([(870, 566), (828, 588)]), fill=INK, width=sc(10))
    # shouting mouth
    d.ellipse(box(782, 648, 838, 700), fill=(110, 36, 28), outline=INK, width=sc(6))
    d.rectangle(box(788, 650, 832, 668), fill=(255, 255, 255))
    # accusing arm stretched toward the cake, finger out
    limb(d, [(748, 706), (668, 676)], (255, 201, 40), 22)
    hand(d, 660, 672, (255, 201, 40), flip=-1)
    d.line(pts([(642, 664), (604, 656)]), fill=(255, 201, 40), width=sc(15))
    d.ellipse(box(594, 646, 616, 668), fill=(255, 201, 40), outline=INK, width=sc(4))
    # other fist on hip
    limb(d, [(896, 660), (940, 716), (902, 748)], (255, 201, 40), 20)


def draw_takeout(d):
    """Leftover takeout box juror, far right, arms crossed, unimpressed."""
    # chopsticks poking out of the top
    d.line(pts([(902, 512), (950, 404)]), fill=BROWN, width=sc(11))
    d.line(pts([(928, 516), (986, 424)]), fill=BROWN, width=sc(11))
    # noodle strand dangling
    d.arc(box(936, 430, 986, 520), start=300, end=140, fill=(255, 214, 120), width=sc(8))
    # box body (tapered)
    d.polygon(pts([(848, 520), (972, 520), (946, 768), (874, 768)]),
              fill=(250, 246, 238), outline=INK, width=sc(8))
    d.rectangle(box(840, 496, 980, 534), fill=(214, 64, 64), outline=INK, width=sc(7))
    # red stripe + circle emblem
    d.polygon(pts([(866, 668), (954, 668), (946, 768), (874, 768)]), fill=(250, 226, 210))
    d.ellipse(box(888, 686, 934, 732), outline=(214, 64, 64), width=sc(7))
    # unimpressed half-lidded eyes looking at the cake
    for x in (888, 934):
        d.ellipse(box(x - 13, 570, x + 13, 600), fill=(255, 255, 255),
                  outline=INK, width=sc(4))
        d.ellipse(box(x - 10, 580, x, 594), fill=INK)
        d.rectangle(box(x - 14, 566, x + 14, 582), fill=(250, 246, 238))
        d.line(pts([(x - 14, 582), (x + 14, 582)]), fill=INK, width=sc(6))
    d.line(pts([(896, 632), (928, 632)]), fill=INK, width=sc(8))
    # arms crossed
    limb(d, [(856, 646), (940, 700)], (250, 246, 238), 18)
    limb(d, [(964, 646), (882, 702)], (250, 246, 238), 18)


def main():
    img = Image.new("RGBA", (W, H), TEAL_DARK + (255,))
    d = draw_background(img)
    # back row first, suspect in front
    draw_pickle_jar(d)
    draw_milk(d)
    draw_cake(d)
    draw_cheese(d)
    draw_takeout(d)
    draw_flashlight_beam(img)
    out = img.convert("RGB").resize((1024, 1024), Image.LANCZOS)
    target = "/output/entry.png"
    try:
        os.makedirs("/output", exist_ok=True)
        out.save(target, optimize=True)
    except OSError:
        target = os.path.join(os.path.dirname(os.path.abspath(__file__)), "entry.png")
        out.save(target, optimize=True)
    print(f"wrote {target} {out.size[0]}x{out.size[1]} {os.path.getsize(target)} bytes")


if __name__ == "__main__":
    main()
