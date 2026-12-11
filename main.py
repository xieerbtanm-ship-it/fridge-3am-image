#!/usr/bin/env python3
"""One Image: The Fridge at 3 A.M.

A standard-library-only renderer for a single 1024x1024 PNG.  Inside a
dark fridge, a bite-missing cake in sunglasses holds its hands up while
the other leftovers interrogate it under a flashlight.
"""

import math
import os
import struct
import zlib

SCALE = 2
SIZE = 1024
WIDTH = HEIGHT = SIZE * SCALE

INK = (18, 32, 38)
DEEP_TEAL = (5, 38, 48)
TEAL = (10, 63, 76)
CREAM = (255, 241, 201)
PINK = (255, 107, 154)
BROWN = (146, 84, 42)
WHITE = (245, 250, 252)


def rgba(color):
    if len(color) == 4:
        return color
    return color + (255,)


class Canvas:
    """Tiny RGBA rasterizer with the handful of shapes this scene needs."""

    def __init__(self, color):
        self.pixels = bytearray(rgba(color) * (WIDTH * HEIGHT))

    def _span(self, y, x0, x1, color):
        if y < 0 or y >= HEIGHT:
            return
        x0 = max(0, int(math.ceil(x0)))
        x1 = min(WIDTH - 1, int(math.floor(x1)))
        if x1 < x0:
            return
        red, green, blue, alpha = rgba(color)
        start = (y * WIDTH + x0) * 4
        count = x1 - x0 + 1
        if alpha == 255:
            self.pixels[start:start + count * 4] = bytes(
                (red, green, blue, 255)) * count
            return
        inverse = 255 - alpha
        pos = start
        for _ in range(count):
            self.pixels[pos] = (red * alpha + self.pixels[pos] * inverse) // 255
            self.pixels[pos + 1] = (
                green * alpha + self.pixels[pos + 1] * inverse) // 255
            self.pixels[pos + 2] = (
                blue * alpha + self.pixels[pos + 2] * inverse) // 255
            self.pixels[pos + 3] = 255
            pos += 4

    @staticmethod
    def _scaled_box(box):
        return tuple(value * SCALE for value in box)

    def rectangle(self, box, fill=None, outline=None, width=1):
        x0, y0, x1, y1 = self._scaled_box(box)
        if fill is not None:
            for y in range(int(y0), int(y1) + 1):
                self._span(y, x0, x1, fill)
        if outline is not None:
            inset = width * SCALE
            for y in range(int(y0), int(y1) + 1):
                if y < y0 + inset or y > y1 - inset:
                    self._span(y, x0, x1, outline)
                else:
                    self._span(y, x0, x0 + inset - 1, outline)
                    self._span(y, x1 - inset + 1, x1, outline)

    def _rounded_span(self, y, x0, x1, y0, y1, radius):
        if y < y0 + radius:
            dy = y0 + radius - y
        elif y > y1 - radius:
            dy = y - (y1 - radius)
        else:
            return x0, x1
        inset = radius - math.sqrt(max(0.0, radius * radius - dy * dy))
        return x0 + inset, x1 - inset

    def rounded_rectangle(self, box, radius, fill=None, outline=None, width=1):
        x0, y0, x1, y1 = self._scaled_box(box)
        radius *= SCALE
        if outline is not None and fill is not None:
            self.rounded_rectangle(box, radius / SCALE, fill=outline)
            inset = width
            inner = (box[0] + inset, box[1] + inset,
                     box[2] - inset, box[3] - inset)
            self.rounded_rectangle(inner, max(0, radius / SCALE - inset),
                                   fill=fill)
            return
        color = fill if fill is not None else outline
        if color is None:
            return
        inner_box = None
        if fill is None:
            inner_box = tuple(value + (width if index < 2 else -width)
                              for index, value in enumerate(box))
            inner_box = self._scaled_box(inner_box)
        for y in range(int(y0), int(y1) + 1):
            left, right = self._rounded_span(y, x0, x1, y0, y1, radius)
            if inner_box is None:
                self._span(y, left, right, color)
            else:
                ix0, iy0, ix1, iy1 = inner_box
                if iy0 <= y <= iy1:
                    inner_left, inner_right = self._rounded_span(
                        y, ix0, ix1, iy0, iy1,
                        max(0.0, radius - width * SCALE))
                    self._span(y, left, inner_left - 1, color)
                    self._span(y, inner_right + 1, right, color)
                else:
                    self._span(y, left, right, color)

    def ellipse(self, box, fill=None, outline=None, width=1):
        x0, y0, x1, y1 = self._scaled_box(box)
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        rx, ry = max(1.0, (x1 - x0) / 2), max(1.0, (y1 - y0) / 2)
        inner_rx = max(0.0, rx - width * SCALE)
        inner_ry = max(0.0, ry - width * SCALE)
        for y in range(int(y0), int(y1) + 1):
            dy = (y - cy) / ry
            if abs(dy) > 1:
                continue
            dx = rx * math.sqrt(max(0.0, 1 - dy * dy))
            if fill is not None:
                self._span(y, cx - dx, cx + dx, fill)
            if outline is not None:
                if inner_rx == 0 or inner_ry == 0 or abs(y - cy) > inner_ry:
                    self._span(y, cx - dx, cx + dx, outline)
                else:
                    idy = (y - cy) / inner_ry
                    idx = inner_rx * math.sqrt(max(0.0, 1 - idy * idy))
                    self._span(y, cx - dx, cx - idx - 1, outline)
                    self._span(y, cx + idx + 1, cx + dx, outline)

    def polygon(self, points, fill=None, outline=None, width=1):
        scaled = [(x * SCALE, y * SCALE) for x, y in points]
        if fill is not None:
            min_y = int(min(point[1] for point in scaled))
            max_y = int(max(point[1] for point in scaled))
            edges = list(zip(scaled, scaled[1:] + scaled[:1]))
            for y in range(min_y, max_y + 1):
                crossings = []
                for (ax, ay), (bx, by) in edges:
                    if ay == by:
                        continue
                    if min(ay, by) <= y < max(ay, by):
                        crossings.append(ax + (y - ay) * (bx - ax) / (by - ay))
                crossings.sort()
                for index in range(0, len(crossings) - 1, 2):
                    self._span(y, crossings[index], crossings[index + 1], fill)
        if outline is not None:
            self.line(points + [points[0]], fill=outline, width=width)

    def line(self, points, fill, width=1):
        radius = width * SCALE / 2
        scaled = [(x * SCALE, y * SCALE) for x, y in points]
        for (ax, ay), (bx, by) in zip(scaled, scaled[1:]):
            length = math.hypot(bx - ax, by - ay)
            steps = max(1, int(length / max(1.0, radius / 2)))
            for step in range(steps + 1):
                ratio = step / steps
                cx = ax + (bx - ax) * ratio
                cy = ay + (by - ay) * ratio
                for y in range(int(cy - radius), int(cy + radius) + 1):
                    dy = y - cy
                    if abs(dy) <= radius:
                        dx = math.sqrt(max(0.0, radius * radius - dy * dy))
                        self._span(y, cx - dx, cx + dx, fill)

    def arc(self, box, start, end, fill, width=1):
        x0, y0, x1, y1 = box
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        rx, ry = (x1 - x0) / 2, (y1 - y0) / 2
        points = []
        steps = max(12, int(abs(end - start) / 3))
        for index in range(steps + 1):
            angle = math.radians(start + (end - start) * index / steps)
            points.append((cx + rx * math.cos(angle),
                           cy + ry * math.sin(angle)))
        self.line(points, fill=fill, width=width)

    def pieslice(self, box, start, end, fill, outline=None, width=1):
        x0, y0, x1, y1 = box
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        rx, ry = (x1 - x0) / 2, (y1 - y0) / 2
        points = [(cx, cy)]
        steps = max(12, int(abs(end - start) / 3))
        for index in range(steps + 1):
            angle = math.radians(start + (end - start) * index / steps)
            points.append((cx + rx * math.cos(angle),
                           cy + ry * math.sin(angle)))
        self.polygon(points, fill=fill)
        if outline is not None:
            self.arc(box, start, end, fill=outline, width=width)

    def downscaled_rgb_rows(self):
        rows = []
        stride = WIDTH * 4
        for y in range(SIZE):
            row = bytearray(SIZE * 3)
            top = (y * SCALE) * stride
            bottom = top + stride
            out = 0
            for x in range(SIZE):
                pos = top + x * SCALE * 4
                below = bottom + x * SCALE * 4
                for channel in range(3):
                    row[out] = (
                        self.pixels[pos + channel]
                        + self.pixels[pos + 4 + channel]
                        + self.pixels[below + channel]
                        + self.pixels[below + 4 + channel] + 2) // 4
                    out += 1
            rows.append(bytes(row))
        return rows


def limb(canvas, points, color, width=16):
    canvas.line(points, fill=color, width=width)
    radius = width / 2
    for x, y in points:
        canvas.ellipse((x - radius, y - radius, x + radius, y + radius),
                       fill=color)


def hand(canvas, x, y, color, flip=1):
    canvas.ellipse((x - 24, y - 24, x + 24, y + 24),
                   fill=color, outline=INK, width=5)
    for dx, dy in ((-18, -26), (0, -34), (18, -26)):
        tip_x = x + dx * flip
        canvas.line([(x + dx * 0.5, y - 12), (tip_x, y + dy)],
                    fill=color, width=13)
        canvas.ellipse((tip_x - 8, y + dy - 8, tip_x + 8, y + dy + 8),
                       fill=color)


def eye(canvas, x, y, radius=11, look=0):
    canvas.ellipse((x - radius, y - radius * 1.25,
                    x + radius, y + radius * 1.25),
                   fill=WHITE, outline=INK, width=4)
    canvas.ellipse((x + look - 5, y - 6, x + look + 5, y + 6), fill=INK)


def draw_clock(canvas):
    canvas.rounded_rectangle((742, 76, 942, 168), 24,
                             fill=(4, 24, 30), outline=(110, 220, 215),
                             width=6)
    # Seven-segment style digits, drawn as strokes so no font file is needed.
    segments = {
        "3": "abgcd",
        "0": "abcdef",
    }
    paths = {
        "a": ((0, 0), (1, 0)),
        "b": ((1, 0), (1, 1)),
        "c": ((1, 1), (1, 2)),
        "d": ((1, 2), (0, 2)),
        "e": ((0, 2), (0, 1)),
        "f": ((0, 1), (0, 0)),
        "g": ((0, 1), (1, 1)),
    }

    def digit(char, left, top, width=34, height=58):
        for name in segments[char]:
            (ax, ay), (bx, by) = paths[name]
            canvas.line([(left + ax * width, top + ay * height / 2),
                         (left + bx * width, top + by * height / 2)],
                        fill=(140, 255, 235), width=9)

    digit("3", 770, 93)
    canvas.ellipse((818, 108, 830, 120), fill=(140, 255, 235))
    canvas.ellipse((818, 132, 830, 144), fill=(140, 255, 235))
    digit("0", 842, 93)
    digit("0", 890, 93)


def draw_background(canvas):
    canvas.rectangle((0, 0, SIZE, SIZE), fill=DEEP_TEAL)
    canvas.rounded_rectangle((36, 30, 988, 994), 46, fill=TEAL,
                             outline=(120, 205, 210), width=10)
    canvas.rounded_rectangle((58, 52, 966, 972), 36,
                             outline=(4, 26, 34, 160), width=8)

    # Layered ellipses approximate the bulb's warm glow.  They are filled
    # with pre-blended opaque colours because this part of the fridge is a
    # flat teal field, which keeps the pure-Python renderer fast.
    for step in range(12):
        inset = step * 17
        strength = 1 - (242 / 255) ** (step + 1)
        glow = tuple(round(base + (warm - base) * strength)
                     for base, warm in zip(TEAL, (255, 211, 120)))
        canvas.ellipse((150 + inset, 90 + inset // 2,
                        900 - inset, 820 - inset // 2), fill=glow)
    canvas.polygon([(512, 92), (250, 760), (780, 760)],
                   fill=(255, 220, 140, 34))

    canvas.ellipse((472, 58, 552, 138), fill=(255, 238, 170),
                   outline=INK, width=6)
    canvas.rectangle((492, 42, 532, 66), fill=(170, 190, 195),
                     outline=INK, width=5)
    for dx, dy in ((-70, 30), (70, 30), (-52, 74), (52, 74)):
        canvas.line([(512 + dx * 0.75, 98 + dy * 0.75),
                     (512 + dx, 98 + dy)],
                    fill=(255, 230, 150), width=7)

    for x, width, height, color in (
            (96, 62, 110, (16, 84, 96)), (178, 48, 84, (14, 74, 88)),
            (806, 54, 96, (16, 84, 96)), (880, 66, 122, (13, 70, 84))):
        canvas.rounded_rectangle((x, 300 - height, x + width, 300), 12,
                                 fill=color)
        canvas.rectangle((x + 8, 284 - height, x + width - 8, 302 - height),
                         fill=(10, 54, 66))
    canvas.rectangle((70, 298, 954, 316), fill=(150, 215, 218))
    canvas.rectangle((70, 316, 954, 326), fill=(6, 42, 52))

    canvas.rectangle((62, 768, 962, 792), fill=(205, 240, 240))
    canvas.rectangle((62, 792, 962, 808), fill=(90, 160, 168))
    for x, width, height in ((120, 58, 120), (205, 44, 92),
                             (760, 52, 112), (845, 64, 132)):
        canvas.rounded_rectangle((x, 958 - height, x + width, 958), 16,
                                 fill=(7, 46, 58))
    canvas.rectangle((70, 956, 954, 972), fill=(70, 130, 140))
    canvas.rounded_rectangle((330, 826, 700, 950), 20, fill=(12, 70, 84),
                             outline=(90, 160, 168), width=5)
    canvas.rounded_rectangle((452, 842, 578, 862), 10,
                             fill=(150, 215, 218))
    for cx in (400, 470, 545, 625):
        canvas.ellipse((cx - 42, 884, cx + 42, 942), fill=(18, 92, 78))
    draw_clock(canvas)


def draw_pickle_jar(canvas):
    canvas.ellipse((282, 750, 330, 774), fill=INK)
    canvas.ellipse((350, 750, 398, 774), fill=INK)
    canvas.rounded_rectangle((276, 520, 404, 766), 30,
                             fill=(170, 225, 205), outline=INK, width=8)
    for x in (302, 340, 374):
        canvas.rounded_rectangle((x - 17, 566, x + 17, 742), 17,
                                 fill=(74, 160, 74), outline=(38, 100, 48),
                                 width=4)
        for y in (600, 648, 696):
            canvas.ellipse((x - 4, y - 4, x + 4, y + 4),
                           fill=(150, 215, 130))
    canvas.rectangle((268, 488, 412, 532), fill=(214, 64, 64),
                     outline=INK, width=7)
    eye(canvas, 316, 612, 12, look=4)
    eye(canvas, 366, 612, 12, look=4)
    canvas.ellipse((328, 652, 356, 690), fill=(90, 30, 30),
                   outline=INK, width=5)
    limb(canvas, [(282, 690), (258, 646)], (170, 225, 205), 16)
    limb(canvas, [(398, 690), (422, 646)], (170, 225, 205), 16)
    hand(canvas, 256, 640, (170, 225, 205))
    hand(canvas, 424, 640, (170, 225, 205))


def draw_milk(canvas):
    canvas.ellipse((112, 748, 168, 776), fill=INK)
    canvas.ellipse((196, 748, 252, 776), fill=INK)
    canvas.rounded_rectangle((102, 392, 264, 764), 18, fill=WHITE,
                             outline=INK, width=8)
    canvas.polygon([(102, 400), (183, 316), (264, 400)],
                   fill=(66, 150, 220), outline=INK, width=8)
    canvas.line([(183, 316), (183, 400)], fill=INK, width=6)
    canvas.rectangle((102, 560, 264, 660), fill=(66, 150, 220))
    canvas.ellipse((152, 578, 214, 640), fill=WHITE)
    canvas.ellipse((162, 590, 192, 616), fill=(40, 60, 80))
    canvas.ellipse((188, 614, 210, 634), fill=(40, 60, 80))
    canvas.ellipse((196, 676, 248, 726), fill=(40, 60, 80))
    eye(canvas, 150, 478, 13, look=5)
    eye(canvas, 216, 478, 13, look=5)
    canvas.line([(130, 448), (168, 462)], fill=INK, width=9)
    canvas.line([(236, 448), (198, 462)], fill=INK, width=9)
    canvas.line([(160, 532), (208, 532)], fill=INK, width=8)
    limb(canvas, [(252, 606), (296, 572)], WHITE, 20)
    hand(canvas, 288, 578, WHITE)
    canvas.polygon([(284, 536), (348, 522), (348, 578), (284, 590)],
                   fill=(240, 180, 40), outline=INK, width=6)
    canvas.ellipse((334, 518, 368, 582), fill=(255, 246, 190),
                   outline=INK, width=6)
    limb(canvas, [(108, 600), (66, 660), (104, 700)], WHITE, 20)


def draw_cake(canvas):
    canvas.ellipse((448, 744, 522, 778), fill=INK)
    canvas.ellipse((548, 744, 622, 778), fill=INK)
    limb(canvas, [(428, 560), (356, 452)], CREAM, 22)
    limb(canvas, [(646, 540), (724, 430)], CREAM, 22)
    hand(canvas, 348, 432, CREAM, flip=-1)
    hand(canvas, 732, 410, CREAM, flip=1)

    canvas.polygon([(404, 768), (428, 392), (646, 392), (672, 768)],
                   fill=CREAM, outline=INK, width=9)
    canvas.polygon([(416, 768), (424, 640), (656, 640), (664, 768)],
                   fill=(255, 205, 120))
    canvas.polygon([(424, 640), (428, 566), (650, 566), (656, 640)],
                   fill=PINK)
    canvas.polygon([(428, 566), (432, 470), (644, 470), (650, 566)],
                   fill=(255, 226, 160))
    canvas.line([(404, 768), (428, 392), (646, 392),
                 (672, 768), (404, 768)], fill=INK, width=9)

    canvas.rectangle((422, 396, 652, 452), fill=PINK)
    for cx, radius in ((452, 26), (512, 32), (572, 26), (626, 22)):
        canvas.ellipse((cx - radius, 452 - radius,
                        cx + radius, 452 + radius), fill=PINK)
    canvas.line([(422, 452), (422, 400), (652, 400)], fill=INK, width=7)

    canvas.line([(492, 392), (516, 344)], fill=(60, 130, 60), width=8)
    canvas.ellipse((448, 356, 520, 428), fill=(220, 36, 60),
                   outline=INK, width=7)
    canvas.ellipse((466, 370, 492, 394), fill=(255, 150, 160))

    # Scalloped bite removed from the upper-right corner.
    for cx, cy, radius, start, end in (
            (566, 398, 30, 0, 180), (612, 404, 34, 0, 190),
            (650, 428, 32, 40, 250), (656, 472, 26, 90, 270)):
        canvas.ellipse((cx - radius, cy - radius,
                        cx + radius, cy + radius), fill=(82, 107, 90))
        canvas.arc((cx - radius, cy - radius, cx + radius, cy + radius),
                   start, end, fill=INK, width=7)

    for cx, cy, radius in (
            (512, 612, 9), (556, 626, 7), (580, 600, 8), (496, 636, 6),
            (470, 756, 8), (612, 758, 9), (540, 760, 6), (470, 588, 7),
            (606, 622, 8), (586, 646, 6), (462, 626, 6)):
        canvas.ellipse((cx - radius, cy - radius,
                        cx + radius, cy + radius), fill=BROWN)

    canvas.line([(428, 512), (472, 500)], fill=INK, width=12)
    canvas.line([(646, 488), (606, 496)], fill=INK, width=12)
    canvas.rounded_rectangle((458, 486, 532, 548), 20, fill=(16, 20, 28),
                             outline=INK, width=6)
    canvas.rounded_rectangle((544, 480, 618, 542), 20, fill=(16, 20, 28),
                             outline=INK, width=6)
    canvas.line([(532, 502), (544, 500)], fill=INK, width=12)
    canvas.line([(472, 536), (500, 496)], fill=(190, 225, 240), width=9)
    canvas.line([(558, 530), (586, 490)], fill=(190, 225, 240), width=9)

    canvas.pieslice((492, 548, 592, 640), 10, 170,
                    fill=(120, 40, 40), outline=INK, width=7)
    canvas.rectangle((502, 578, 582, 598), fill=WHITE)
    for x in (522, 542, 562):
        canvas.line([(x, 578), (x, 598)], fill=INK, width=4)

    canvas.polygon([(676, 516), (654, 562), (698, 562)],
                   fill=(120, 205, 255), outline=INK, width=5)
    canvas.ellipse((654, 546, 698, 590), fill=(120, 205, 255),
                   outline=INK, width=5)


def draw_cheese(canvas):
    canvas.ellipse((716, 748, 776, 776), fill=INK)
    canvas.ellipse((816, 748, 876, 776), fill=INK)
    canvas.polygon([(692, 700), (900, 470), (900, 768), (716, 768)],
                   fill=(255, 201, 40), outline=INK, width=9)
    canvas.polygon([(872, 500), (900, 470), (900, 768), (872, 768)],
                   fill=(240, 150, 30))
    canvas.line([(692, 700), (900, 470), (900, 768),
                 (716, 768), (692, 700)], fill=INK, width=9)
    for cx, cy, radius in ((812, 700, 30), (852, 612, 20),
                           (776, 748, 16), (836, 560, 13)):
        canvas.ellipse((cx - radius, cy - radius,
                        cx + radius, cy + radius),
                       fill=(232, 164, 24), outline=(190, 124, 16), width=4)
    eye(canvas, 786, 616, 13, look=-6)
    eye(canvas, 846, 600, 13, look=-6)
    canvas.line([(762, 580), (806, 600)], fill=INK, width=10)
    canvas.line([(870, 566), (828, 588)], fill=INK, width=10)
    canvas.ellipse((782, 648, 838, 700), fill=(110, 36, 28),
                   outline=INK, width=6)
    canvas.rectangle((788, 650, 832, 668), fill=WHITE)
    limb(canvas, [(748, 706), (668, 676)], (255, 201, 40), 22)
    hand(canvas, 660, 672, (255, 201, 40), flip=-1)
    canvas.line([(642, 664), (604, 656)], fill=(255, 201, 40), width=15)
    canvas.ellipse((594, 646, 616, 668), fill=(255, 201, 40),
                   outline=INK, width=4)
    limb(canvas, [(896, 660), (940, 716), (902, 748)], (255, 201, 40), 20)


def draw_takeout(canvas):
    canvas.line([(902, 512), (950, 404)], fill=BROWN, width=11)
    canvas.line([(928, 516), (986, 424)], fill=BROWN, width=11)
    canvas.arc((936, 430, 986, 520), 300, 500,
               fill=(255, 214, 120), width=8)
    canvas.polygon([(848, 520), (972, 520), (946, 768), (874, 768)],
                   fill=(250, 246, 238), outline=INK, width=8)
    canvas.rectangle((840, 496, 980, 534), fill=(214, 64, 64),
                     outline=INK, width=7)
    canvas.polygon([(866, 668), (954, 668), (946, 768), (874, 768)],
                   fill=(250, 226, 210))
    canvas.ellipse((888, 686, 934, 732), outline=(214, 64, 64), width=7)
    for x in (888, 934):
        canvas.ellipse((x - 13, 570, x + 13, 600), fill=WHITE,
                       outline=INK, width=4)
        canvas.ellipse((x - 10, 580, x, 594), fill=INK)
        canvas.rectangle((x - 14, 566, x + 14, 582),
                         fill=(250, 246, 238))
        canvas.line([(x - 14, 582), (x + 14, 582)], fill=INK, width=6)
    canvas.line([(896, 632), (928, 632)], fill=INK, width=8)
    limb(canvas, [(856, 646), (940, 700)], (250, 246, 238), 18)
    limb(canvas, [(964, 646), (882, 702)], (250, 246, 238), 18)


def draw_flashlight_beam(canvas):
    for expand, alpha in ((34, 20), (20, 30), (8, 42), (0, 58)):
        canvas.polygon([(360, 550), (545, 430 - expand),
                        (545, 680 + expand)],
                       fill=(255, 240, 170, alpha))
    canvas.ellipse((455, 440, 575, 665), fill=(255, 246, 200, 54))
    canvas.line([(362, 532), (545, 432)],
                fill=(255, 248, 205, 150), width=7)
    canvas.line([(362, 572), (545, 678)],
                fill=(255, 248, 205, 120), width=7)


def png_chunk(kind, data):
    return (struct.pack(">I", len(data)) + kind + data
            + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF))


def write_png(path, rows):
    raw = b"".join(b"\x00" + row for row in rows)
    header = struct.pack(">IIBBBBB", SIZE, SIZE, 8, 2, 0, 0, 0)
    payload = (b"\x89PNG\r\n\x1a\n"
               + png_chunk(b"IHDR", header)
               + png_chunk(b"IDAT", zlib.compress(raw, 9))
               + png_chunk(b"IEND", b""))
    with open(path, "wb") as handle:
        handle.write(payload)
    return len(payload)


def main():
    canvas = Canvas(DEEP_TEAL)
    draw_background(canvas)
    draw_pickle_jar(canvas)
    draw_milk(canvas)
    draw_cake(canvas)
    draw_cheese(canvas)
    draw_takeout(canvas)
    draw_flashlight_beam(canvas)

    target = "/output/entry.png"
    try:
        os.makedirs("/output", exist_ok=True)
        size = write_png(target, canvas.downscaled_rgb_rows())
    except OSError:
        target = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                              "entry.png")
        size = write_png(target, canvas.downscaled_rgb_rows())
    print(f"wrote {target} {SIZE}x{SIZE} {size} bytes")


if __name__ == "__main__":
    main()
