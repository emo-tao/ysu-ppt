"""Draw the fictional desktop shelf in the two example outlines.

Run with Python 3.10+ to refresh examples/diagrams. The only inputs are
the dimensions below, expressed in millimetres. No fonts or libraries
outside the Python standard library are required.
"""
import math
import struct
import zlib
from pathlib import Path


OUT = Path(__file__).resolve().parent / "diagrams"
W, D, H = 340, 180, 120
SIDE, DECK = 10, 12
INK, LINE, MEASURE = "153657", "B6C8D8", "087A80"
LEG = ("38628A", "193B60", "7897B4")
TOP = ("8EB0CF", "6586AB", "D4E6F5")
BOX = ("F6B470", "D47434", "FFE2B6")
RIM = ("E68C45", "B95A27", "FDD396")


def chunk(tag, data):
    def u32(n):
        return struct.pack(">I", n)
    return u32(len(data)) + tag + data + u32(zlib.crc32(tag + data))


def save_png(name, pixels, w, h):
    """Downsample the 2x RGB canvas and write a PNG without metadata."""
    rows = bytearray()
    n = 6*w
    for y in range(h):
        row = 2*y*n
        a = pixels[row:row+n]
        b = pixels[row+n:row+2*n]
        colors = [
            bytes((i+j+k+l+2)//4 for i, j, k, l in
                  zip(a[c::6], a[c+3::6], b[c::6], b[c+3::6]))
            for c in range(3)
        ]
        line = bytearray(3*w)
        for c in range(3):
            line[c::3] = colors[c]
        rows.append(0)
        rows.extend(line)
    header = struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)
    data = (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", header)
            + chunk(b"IDAT", zlib.compress(rows, 8)) + chunk(b"IEND", b""))
    (OUT / (name + ".png")).write_bytes(data)


class Drawing:
    """Opaque vector layers in an upward-positive coordinate system."""
    def __init__(self):
        self.layers = []

    def line(self, a, b, color=INK, weight=1):
        x, y = a
        u, v = b
        k = weight / (2 * math.hypot(v-y, u-x))
        dx, dy = (v-y)*k, (x-u)*k
        self.poly([(x+dx, y+dy), (u+dx, v+dy),
                   (u-dx, v-dy), (x-dx, y-dy)], color)

    def poly(self, points, color, outline=None):
        self.layers.append((points, bytes.fromhex(color)))
        if outline:
            for a, b in zip(points, points[1:] + points[:1]):
                self.line(a, b, outline, .85)

    def rect(self, x, y, w, h, color, outline=None):
        self.poly([(x,y), (x+w,y), (x+w,y+h), (x,y+h)], color, outline)

    def dim(self, x, right, y, half=6, color=MEASURE):
        self.line((x, y-half), (x, y+half), color, 1.35)
        self.line((right, y-half), (right, y+half), color, 1.35)
        self.line((x, y), (right, y), color, 1.2)
        for edge, sign in [(x, 1), (right, -1)]:
            self.poly([(edge, y), (edge+sign*6, y+2.3), (edge+sign*6, y-2.3)], color)

    def render(self, name, width=1060, frame=None):
        xs, ys = zip(*(pt for points, _ in self.layers for pt in points))
        x0, y0, x1, y1 = frame or (min(xs), min(ys), max(xs), max(ys))
        margin = (x1-x0)*.021
        scale = 2*width/(x1-x0+2*margin)
        height = math.ceil((y1-y0+2*margin)*scale/2)
        bitmap = bytearray(b"\xff" * (12*width*height))
        # Intersect each scanline with the edges of the current polygon.
        for layer, fill in self.layers:
            pts = [((x-x0+margin)*scale, (y1-y+margin)*scale) for x, y in layer]
            edges = [(x, y, u, v) for (x, y), (u, v) in zip(pts, pts[1:]+pts[:1]) if y != v]
            ylo, yhi = min(p[1] for p in pts), max(p[1] for p in pts)
            for row in range(max(0, int(ylo)), min(2*height, math.ceil(yhi))):
                at = row + .5
                cuts = sorted(round(x+(at-y)*(u-x)/(v-y)) for x, y, u, v in edges
                              if (y <= at < v) or (v <= at < y))
                for left, right in zip(cuts[::2], cuts[1::2]):
                    start, end = max(left, 0), min(right, 2*width)
                    if start < end:
                        off = 6*width*row
                        bitmap[off+3*start:off+3*end] = fill*(end-start)
        save_png(name, bitmap, width, height)


def iso(x, y, z):
    return x + .48*y, z - .12*x + .34*y


def block(d, x, y, z, w, depth, h, palette):
    """Visible faces of an axis-aligned rectangular part."""
    a, b, c = x+w, y+depth, z+h
    front, side, top = palette
    d.poly([iso(x,y,z), iso(a,y,z), iso(a,y,c), iso(x,y,c)], front, INK)
    d.poly([iso(a,y,z), iso(a,b,z), iso(a,b,c), iso(a,y,c)], side, INK)
    d.poly([iso(x,y,c), iso(a,y,c), iso(a,b,c), iso(x,b,c)], top, INK)


def tray(d, y=10, width=280):
    """The rim and handle are included in the outer width."""
    x = (W-width)/2
    block(d, x+2, y, 0, width-4, 160, 82, BOX)
    block(d, x, y-1, 82, width, 162, 8, RIM)
    d.poly([iso(x+6, y+6, 90), iso(x+width-6, y+6, 90),
            iso(x+width-6, y+154, 90), iso(x+6, y+154, 90)], "BE642D", INK)
    d.poly([iso(x+6, y+6, 90), iso(x+width-18, y+6, 90),
            iso(x+width-18, y+115, 90), iso(x+6, y+115, 90)], "E89550")
    for z, shade in [(9, "CF7836"), (78, "FFE0B7")]:
        d.line(iso(x+7, y, z), iso(x+width-7, y, z), shade, 1.5)
    m = W/2
    d.poly([iso(m+u,y,v) for u, v in
            [(-34,62), (34,62), (29,49), (25,47), (-25,47), (-29,49)]], "984B25", "A45127")
    d.line(iso(m-31,y,61),iso(m+31,y,61), "77341D", 2)


def assembly(name, *, legs=True, top=True, box=False, explode=0,
             pull=0, inset=5, width=280, single=False, banner=False):
    d = Drawing()
    if legs and not single:
        block(d, inset, 0, 0, SIDE, D, H, LEG)
    if box:
        tray(d, y=10-pull, width=width)
    if legs:
        block(d, W-inset-SIDE, 0, 0, SIDE, D, H, LEG)
    if explode:
        for x in [inset+SIDE/2, W-inset-SIDE/2]:
            for y in [4, D-4]:
                for z in range(H+3, H+explode-3, 9):
                    d.line(iso(x,y,z), iso(x,y,z+5), MEASURE, 1.25)
    if top:
        block(d, 0, 0, H+explode, W, D, DECK, TOP)
    d.render(name, 1560 if banner else (610 if single else 960))


def front(name, inset=5, detail=""):
    d = Drawing()
    # Orthographic projections share an identical scale and framing.
    for x in [inset, W-inset-SIDE]:
        d.rect(x, 0, SIDE, H, LEG[0], INK)
    d.rect(0,H,W,DECK,TOP[0],INK)
    d.rect(32,0,276,82,BOX[0],INK)
    d.rect(30,82,280,8,RIM[0],INK)
    d.poly([(136,62),(204,62),(199,49),(195,47),(145,47),(141,49)],"984B25")
    d.line((33,9),(307,9),"CF7836",1.6)
    d.line((-6,0),(W+6,0), LINE,1.5)
    if detail == "center":
        for y in range(-6,H+DECK+6,11):
            d.line((W/2,y),(W/2,y+6),INK,1.6)
    if detail == "gaps":
        for left in [15,310]:
            d.rect(left+1,1,13,90,"C6EAE6")
            d.dim(left, left+15, 102)
    d.render(name, 1140, (-7,-8,W+7,H+DECK+13))


def span(name, outer=False):
    d = Drawing()
    if outer:
        d.rect(31,0,278,60,BOX[0],INK)
        d.rect(29,60,282,8,RIM[0],INK)
        d.poly([(136,43),(204,43),(199,30),(141,30)],"984B25")
        d.dim(29,311,85)
    else:
        for x in [7, W-7-SIDE]:
            d.rect(x,0,SIDE,76,LEG[0],INK)
        d.rect(0,76,W,DECK,TOP[0],INK)
        d.dim(17,323,40)
    d.render(name, 800, (-2,-2,W+2,96))


def closeup(shift):
    """A split view magnifies the clearances at the two ends equally."""
    d = Drawing()
    for edge, sign, gap in [(28, 1, 12+shift), (146, -1, 12-shift)]:
        a = edge + sign*gap*3
        d.rect(min(edge, edge-sign*25), 0, 25, 85, LEG[0], INK)
        inner = 84 if sign==1 else 90
        d.rect(min(a, inner), 0, abs(inner-a), 60, BOX[0], INK)
        d.rect(min(a, inner), 60, abs(inner-a), 6, RIM[0], INK)
        color = MEASURE if gap >= 10 else "BA4129"
        d.rect(min(edge,a)+1, 0, abs(edge-a)-2, 65, "DDF3EF" if gap>=10 else "FFE4DC")
        d.dim(min(edge,a), max(edge,a), 76, color=color)
    d.rect(83, -1, 8, 69, "FFFFFF")
    for x in [84,90]:
        d.line((x-3,-1),(x+3,68),"FFFFFF",4)
        d.line((x-3,-1),(x+3,68),INK,.8)
    d.render("offset-"+str(shift),760)


def main():
    OUT.mkdir(exist_ok=True)
    assembly("shelf", box=True, banner=True)
    assembly("empty")
    assembly("top", legs=False)
    assembly("pair", top=False)
    assembly("support", top=False, single=True)
    assembly("box", legs=False, top=False, box=True)
    assembly("exploded", explode=72)
    assembly("insertion", box=True, pull=101)
    assembly("reduced", box=True, inset=7, width=282)
    front("front-a", inset=15)
    front("front-b")
    front("centered", detail="center")
    front("gaps", detail="gaps")
    span("internal-span")
    span("box-span", outer=True)
    for shift in [0,2,3]:
        closeup(shift)


if __name__ == "__main__":
    main()
