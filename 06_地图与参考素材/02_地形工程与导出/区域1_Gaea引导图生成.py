"""Rebuild the Anan height guide from the original 1024 x 611 Azgaar screenshot."""
import argparse
from pathlib import Path
import struct

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as nd
from scipy.interpolate import PchipInterpolator


def smooth(t):
    t = np.clip(t, 0, 1)
    return t * t * (3 - 2 * t)


def repair(mask):
    # Fill enclosed lettering and province strokes, preserving the two mapped lakes.
    holes = nd.binary_fill_holes(mask) & ~mask
    labels, _ = nd.label(holes)
    counts = np.bincount(labels.ravel())
    keep = (labels != 0) & (counts[labels] < 1600)
    for x, y in [(119, 235), (161, 303)]:
        keep[labels == labels[y - TOP, x]] = False
    return mask | keep


TOP, WIDTH, SIDE = 128, 460, 1024


def source_masks(image):
    rgb = np.asarray(image.convert("RGB"), dtype=float)[TOP:TOP + WIDTH, :WIDTH].copy()
    # Sample the unlabelled land at the west edge to compensate for screenshot shading.
    reference = np.percentile(rgb[388-TOP:435-TOP, :48], 80, axis=0)
    rgb[:, :48] *= np.array([199, 212, 231]) / reference
    r, g, b = rgb.transpose(2, 0, 1)
    anan = (r > 176) & (g-r > 1) & (g-r < 25) & (b-g < 32) & (r < 222)
    anan = repair(anan)
    labels, _ = nd.label(anan, structure=np.ones((3, 3)))
    # Mainland and blue-grey offshore islands visible in this screenshot.
    seeds = [(140, 410), (345, 390), (359, 471), (418, 469), (447, 483)]
    selected = {labels[y-TOP, x] for x, y in seeds} - {0}
    land = np.isin(labels, list(selected))
    neighbours = ((r-g > 2) & (r > 186)) | ((r >= 222) & (g >= 222))
    all_land = nd.binary_closing(land | neighbours, border_value=0) | land | neighbours
    return land, all_land


def resample(mask, coords):
    signed = nd.distance_transform_edt(mask) - nd.distance_transform_edt(~mask)
    return nd.map_coordinates(nd.gaussian_filter(signed, .72, mode="nearest"),
                              coords, order=1, mode="nearest")


def build(image):
    region, terrain = source_masks(image)
    y, x = (np.indices((SIDE, SIDE)) + .5) * WIDTH / SIDE - .5
    coords = [y, x]
    outline = resample(region, coords)
    shore = resample(terrain, coords)
    y += TOP

    def oval(cx, cy, rx, ry):
        return ((x-cx)/rx)**2 + ((y-cy)/ry)**2

    base = .31 + .035*np.cos((x-120)/66) + .025*np.sin((y-320)/44)
    lowlands = np.exp(-oval(51, 474, 117, 87)**1.7)
    base = base*(1-lowlands) + (.206 + .021*np.sin(x/19 + y/31))*lowlands
    plateau = np.exp(-oval(135, 359, 76, 49)**2.5)
    base = base*(1-plateau) + .433*plateau

    axis = 245 - .59*(y-447) + 3*np.sin((y-447)/22)
    cut = .182*np.exp(-.5*((x-axis)/7.6)**2 - ((y-447)/66)**4)
    inside = outline > 0
    surface = np.where(inside, (base-cut)*smooth(shore/8), 0)
    # Extend the cross-region watershed to the canvas edges in screenshot coordinates.
    frontier = PchipInterpolator(
        [-10, 40, 90, 135, 166, 186, 209, 236, 266, 299, 351, 403, 461],
        [88, 161, 219, 227, 250, 285, 305, 321, 326, 328, 339, 337, 347],
    )(x)
    inland = frontier - y  # positive on the region 2 side
    along = x + .37 * (y - 270)
    fold = inland + 7*np.sin(along/37) + 3*np.sin(along/16 + inland/58)
    # Broad overlapping crests and saddles across the entire mountain interior.
    crests = np.zeros_like(x)
    for offset, width, strength, phase in [(0, 14, .173, 0), (48, 18, .15, 1.9),
                                            (103, 20, .175, .8), (167, 23, .16, 3),
                                            (231, 20, .14, 2)]:
        center = offset + 8*np.sin(along/52 + phase)
        crests += strength*(.81+.19*np.cos(along/26+phase))*np.exp(-.5*((fold-center)/width)**2)
    highlands = .765 + .012*np.cos(along/48-inland/61) + .94*crests

    # Oblique spurs push the toe of the slope toward the capital at different lengths.
    spurs = np.zeros_like(x)
    for cx, reach, width, lean in [(98, 23, 13, .21), (166, 37, 14, .44),
                                   (216, 26, 11, .29), (268, 33, 16, .48),
                                   (322, 22, 13, .38), (402, 26, 18, .3)]:
        axis_x = cx + lean*np.minimum(inland, 0) + 4*np.sin(inland/22)
        spurs += reach*np.exp(-.5*((x-axis_x)/width)**2)
    blend = smooth(1 + inland/(54+spurs))
    surface += blend*(highlands-surface)
    inside |= blend > 0
    assert highlands[inland >= 0].min() >= .75
    assert highlands[inland >= 0].max() <= .95
    return np.rint(65535*np.clip(surface, 0, 1)).astype(np.uint16), inside


def preview(height):
    stops = [0, .025, .15, .25, .40, .45, .65, .80, .95, 1]
    colors = np.array([(29,57,82),(80,155,153),(129,183,143),(170,196,135),
                       (211,198,132),(225,193,130),(194,146,107),(170,135,125),
                       (251,244,230),(255,255,255)])
    z = np.asarray(Image.fromarray(height.astype("float32")/65535).resize((460,460),
                   Image.Resampling.BILINEAR))
    def color(v):
        return np.stack([np.interp(v, stops, c) for c in colors.T], axis=-1).astype("uint8")
    canvas = Image.new("RGB", (460, 498), (26, 44, 59))
    canvas.paste(Image.fromarray(color(z)), (0, 0))
    bar = np.tile(np.linspace(0,1,421), (7,1))
    canvas.paste(Image.fromarray(color(bar)), (19,469))
    draw = ImageDraw.Draw(canvas)
    for n in range(5):
        draw.text((19+n*105,480), f"{25*n}%", fill="white", anchor="mt")
    return canvas


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("screenshot", type=Path)
    parser.add_argument("--out", type=Path, default=Path(__file__).resolve().parent)
    args = parser.parse_args()
    with Image.open(args.screenshot) as image:
        if image.size != (1024,611):
            parser.error("Expected original 1024 x 611 screenshot")
        height, inside = build(image)
    stem = "区域1_Gaea引导底图_1024x1024_16bit"
    dest = args.out / (stem + ".png")
    thumb = args.out / (stem + "_预览.png")
    with dest.open("wb") as stream:
        Image.fromarray(height).save(stream, format="PNG")
    with thumb.open("wb") as stream:
        preview(height).save(stream, format="PNG")
    assert struct.unpack(">IIBB", dest.read_bytes()[16:26]) == (1024,1024,16,0)
    with Image.open(dest) as img:
        assert np.array_equal(np.asarray(img),height)
    assert np.max(height[~inside]) == 0
    for label, sx, sy in [("SW",51,474),("capital",135,359),("rift",245,447),
                          ("rift flank",269,447),("ridge",236,321)]:
        print(label, round(100*int(height[round((sy-TOP+.5)*SIDE/WIDTH-.5),
                                         round((sx+.5)*SIDE/WIDTH-.5)])/65535, 2))
    print("peak", round(100*int(height.max())/65535,2))


if __name__ == "__main__":
    main()




