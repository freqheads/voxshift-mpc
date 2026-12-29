#!/usr/bin/env python3
"""Slice the owner's original concept into shared native-control images.

The owner explicitly requested scripted slicing to preserve the original art.
Coordinates are measured in the original 1774x887 concept, then fitted to MPC.
"""
import hashlib
import json
import math
from pathlib import Path
import shutil
import struct

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont, __version__ as PILLOW_VERSION

ROOT = Path(__file__).resolve().parents[2]
PROJECT = ROOT/'plugins/VoxShift'
SOURCE = ROOT/'mpc-skin/artwork-input/concept.png'
BRAND_PLATE = ROOT/'mpc-skin/artwork-input/concept-logo-plate.png'
BRAND_LOGO = ROOT/'mpc-skin/assets/freqheads-logo.png'
BRAND_PLATE_BOX = (1148, 19, 1730, 147)
SIZE = (1280, 628)
FRAMES = 65
FADER_FRAMES = 49
KNOBS = {
    'pitch': ((78, 259, 416, 540), (247, 423), 111),
    'formant': ((503, 259, 847, 540), (674, 423), 111),
    'drive': ((885, 279, 1160, 530), (1024, 424), 88),
    'mix': ((1181, 279, 1458, 530), (1319, 423), 88),
}
# Authored source-art stroke regions, with exclusive right/bottom coordinates.
# Each list contains the 21 actual scale strokes. Bright neutral arc glints
# are deliberately excluded; a broad radial color mask cannot separate them.
KNOB_TICK_REGIONS = {
    'pitch': ((118,503,128,512), (105,479,112,483), (91,451,103,457),
              (91,421,98,423), (90,387,102,391), (104,357,111,361),
              (118,326,128,335), (146,302,152,309), (174,279,181,290),
              (210,270,214,278), (245,262,248,275), (280,270,283,278),
              (311,279,319,291), (340,303,346,309), (362,326,373,335),
              (378,357,386,362), (387,386,399,392), (390,420,416,424),
              (385,451,398,457), (376,479,384,484), (361,503,372,512)),
    'formant': ((548,503,559,512), (536,479,543,484), (522,451,534,457),
                (506,420,530,424), (522,386,534,391), (535,357,543,362),
                (549,326,560,335), (577,302,583,309), (604,279,612,291),
                (640,270,644,279), (674,263,678,275), (709,271,712,279),
                (740,279,748,291), (768,302,775,310), (791,326,801,335),
                (807,357,815,362), (816,386,828,391), (819,421,827,423),
                (815,451,827,457), (806,479,813,483), (790,503,801,512)),
    'drive': ((917,490,927,498), (907,469,914,473), (895,443,906,448),
              (896,418,903,420), (896,388,907,393), (909,366,915,370),
              (919,341,929,350), (942,323,948,330), (964,303,972,315),
              (994,297,997,304), (1021,290,1025,301), (1049,298,1053,305),
              (1075,304,1082,315), (1098,324,1103,329), (1116,341,1126,350),
              (1130,366,1135,370), (1137,388,1148,394), (1141,418,1148,420),
              (1138,443,1150,448), (1131,469,1137,473), (1118,490,1128,498)),
    'mix': ((1213,492,1223,500), (1203,470,1209,474), (1190,443,1201,448),
            (1192,418,1198,420), (1191,388,1202,393), (1204,366,1210,369),
            (1215,341,1225,349), (1238,323,1243,329), (1261,303,1268,314),
            (1290,297,1293,304), (1318,290,1322,301), (1347,297,1350,304),
            (1372,303,1380,315), (1395,323,1401,329), (1414,341,1423,350),
            (1427,366,1433,370), (1434,388,1446,393), (1439,418,1446,420),
            (1436,443,1448,448), (1429,470,1435,474), (1416,492,1426,500)),
}
READOUTS = {'Pitch': (137, 202, 363, 245), 'Formant': (568, 202, 790, 245),
            'Drive': (937, 212, 1107, 250), 'Mix': (1234, 212, 1407, 250),
            'Output': (1526, 232, 1697, 265), 'Preset': (594, 795, 1096, 842)}
BUTTONS = {'link': (410, 359, 513, 495), 'bypass': (53, 779, 288, 858),
           'transpose': (349, 622, 699, 727), 'quantize': (699, 622, 1053, 727),
           'robot': (1053, 622, 1406, 727)}
METERS = {'meter-left': (1504, 299, 1540, 705), 'meter-right': (1676, 299, 1713, 705)}
# Include the concept's painted glow plus a three-source-pixel fitting guard.
# These artwork footprints do not change the logical meter or hold geometry.
METER_FOOTPRINTS = {'meter-left': (1493, 299, 1549, 705),
                    'meter-right': (1671, 299, 1731, 705)}
# Source-pixel gutter boundaries for the 23 painted cells in each meter.
METER_CELL_EDGES = (4, 20, 37, 53, 70, 88, 106, 124, 142, 158, 174, 192,
                    209, 227, 244, 262, 280, 298, 314, 332, 349, 366, 384, 402)
METER_CLIP_CELLS = 2
METER_NORMAL_CELLS = len(METER_CELL_EDGES)-1-METER_CLIP_CELLS
# The original top tick has bright native rows 235..236. Its lower edge is
# source y335 (local36), immediately below the two upper painted cell faces.
METER_ZERO_SOURCE_Y = 36
METER_ZERO_Y = 237
METER_HOLD_RGBA = (220, 255, 250, 230)
METER_SCALE_LABELS = ({'text': '0', 'bounds': [1119, 231, 10, 12]},
                      {'text': '0', 'bounds': [1196, 231, 10, 12]},
                      {'text': 'dBFS', 'bounds': [1077, 195, 41, 12]},
                      {'text': 'dBFS', 'bounds': [1206, 195, 43, 12]})
FADER = (1564, 297, 1657, 707)
BASELINE_RGBA_BYTES = 52_678_084
MAX_RGBA_BYTES = BASELINE_RGBA_BYTES // 10
MAX_PNG_BYTES = 2_054_487


def bounds(box):
    x0, y0, x1, y1 = box
    a, b, c, d = (round(x0*SIZE[0]/1774), round(y0*SIZE[1]/887),
                  round(x1*SIZE[0]/1774), round(y1*SIZE[1]/887))
    return (a, b, c-a, d-b)


def fit(image, box):
    return image.resize(bounds(box)[2:], Image.Resampling.LANCZOS)


def apply_header_branding(background):
    """Replace the baked logo while keeping the concept's frame and tagline."""
    left, top, right, bottom = BRAND_PLATE_BOX
    with Image.open(BRAND_PLATE) as plate:
        if plate.size != (right-left, bottom-top):
            raise ValueError('Unexpected FreqHeads header plate dimensions')
        # The plate needs to cover the old headphones below the wordmark.
        # Keep the lower-right tagline outside the feathered replacement.
        with Image.new('L', plate.size) as mask:
            ImageDraw.Draw(mask).polygon(
                [(5, 5), (575, 5), (575, 99), (149, 99), (149, 122), (5, 122)],
                fill=255)
            with mask.filter(ImageFilter.GaussianBlur(1.5)) as edge:
                background.paste(plate, (left, top), edge)
    with Image.open(BRAND_LOGO) as source:
        with source.getchannel('A').point(lambda alpha: 255 if alpha >= 32 else 0) as visible:
            with source.crop(visible.getbbox()) as logo:
                logo.thumbnail((460, 94), Image.Resampling.LANCZOS)
                background.alpha_composite(logo, (1502-logo.width//2, 22))


def desaturate_glow(image):
    a = np.asarray(image).astype('float32')
    chroma = a[:, :, :3].max(2)-a[:, :, :3].min(2)
    purple = ((a[:, :, 2]-a[:, :, 1] > 18) & (chroma > 25))
    grey = a[:, :, :3].mean(2)*.60
    a[purple, :3] = np.repeat(grey[purple, None], 3, axis=1)
    return Image.fromarray(a.clip(0, 255).astype('uint8'))


def knob_tick_materials(source, box):
    """Return owned native tick mask/source images for a concept knob.

    Only the authored scale strokes supply bright neutral cores. A one-source-
    pixel guard retains their antialiasing, followed by the normal global fit
    and a small fitting guard. The reference is cropped from the globally
    fitted original panel so cross-boundary strokes join its static pixels
    exactly. Both returned Pillow images must be closed by the caller.
    """
    name = next((name for name, geometry in KNOBS.items() if geometry[0] == box), None)
    if name is None:
        raise ValueError('Unknown concept knob geometry')
    rgb = np.asarray(source)[:, :, :3].astype('int16')
    allowed = np.zeros(rgb.shape[:2], dtype=bool)
    for left, top, right, bottom in KNOB_TICK_REGIONS[name]:
        allowed[top:bottom, left:right] = True
    core = allowed & (rgb.min(2)>130) & (rgb.max(2)-rgb.min(2)<30)
    guard = Image.fromarray(np.uint8(core*255)).filter(ImageFilter.MaxFilter(3))
    fitted_guard = guard.resize(SIZE, Image.Resampling.LANCZOS)
    fitted_source = source.resize(SIZE, Image.Resampling.LANCZOS)
    x, y, width, height = bounds(box)
    native_box = (x, y, x+width, y+height)
    pixels = np.asarray(fitted_guard.crop(native_box))
    reference = fitted_source.crop(native_box)
    restore = pixels > 16
    if name == 'mix':
        # Its painted arc blooms behind the scale. Restore the authored white
        # strokes and neutral antialiasing, not violet halo pixels beside them.
        rgb = np.asarray(reference)[:, :, :3].astype('int16')
        restore &= np.minimum(rgb[:, :, 0]-rgb[:, :, 1], rgb[:, :, 2]-rgb[:, :, 1]) <= 12
    mask = Image.fromarray(np.uint8(restore*255))
    for image in (guard, fitted_guard, fitted_source):
        image.close()
    return mask, reference


def _small_knob_unlit_track(full, raw, clean, rr, theta, center,
                           painted_end=(255, 270), outer_guard=(120, 132),
                           protect_source_ticks=True):
    """Recover a small knob's track from its own unpainted right sector.

    Drive and Mix have the same measured body size but different painted arc
    endpoints. Their own radial materials retain the chrome-to-track spacing;
    the larger Pitch track cannot supply their unlit body geometry. Fill the
    old painted sector with smooth guards and preserve neutral scale strokes.
    The face/chrome inside source radius84 are outside this repair. The default
    endpoint retains the established Drive extraction byte for byte.
    """
    radial = np.arange(180)
    profiles = []
    for degrees in range(-45, 46, 5):
        angle = math.radians(degrees)
        profiles.append(full[np.rint(center[1]+radial*np.sin(angle)).astype(int),
                             np.rint(center[0]+radial*np.cos(angle)).astype(int), :3])
    profile = np.median(profiles, axis=0)

    def smooth(low, high, values):
        t = np.clip((values-low)/(high-low), 0, 1)
        return t*t*(3-2*t)

    mask = smooth(84,88,rr)*(1-smooth(*outer_guard,rr))
    mask *= smooth(120,135,theta)*(1-smooth(*painted_end,theta))
    rgb = raw[:, :, :3].astype('int16')
    purple = np.minimum(rgb[:, :, 0]-rgb[:, :, 1], rgb[:, :, 2]-rgb[:, :, 1])
    ticks = (rr>117) & (rgb.min(2)>70) & (purple<8)
    if protect_source_ticks:
        protection = Image.fromarray(np.uint8(ticks*255)).filter(ImageFilter.MaxFilter(5))
        protection = protection.filter(ImageFilter.GaussianBlur(.7))
        mask *= 1-np.maximum(np.asarray(protection).astype(float)/255, ticks)
        protection.close()
    material = profile[np.clip(np.rint(rr).astype(int), 0, len(profile)-1)]
    clean[:, :, :3] = clean[:, :, :3]*(1-mask[:, :, None])+material*mask[:, :, None]
    return clean


def _knob_source_parts(source, box, center, radius):
    """Recover the original materials before any native-size image fitting."""
    original = source.crop(box).convert('RGBA')
    cx, cy = center[0]-box[0], center[1]-box[1]
    yy, xx = np.mgrid[:original.height, :original.width]
    rr = np.sqrt((xx-cx)**2+(yy-cy)**2)
    raw = np.asarray(original).copy()
    # Clone a neighbouring angular slice of the same brushed-metal face under
    # the fixed concept pointer, leaving its lighting and concentric machining.
    rect = Image.new('L', original.size)
    ImageDraw.Draw(rect).rounded_rectangle((cx-19, cy-radius*.88, cx+19, cy-radius*.39), radius=9, fill=255)
    mask = np.asarray(rect.filter(ImageFilter.GaussianBlur(3))).astype('float32')/255
    saturation = np.maximum(raw[:, :, 0], raw[:, :, 2]).astype(float)-raw[:, :, 1]
    clean = raw.astype('float32')
    angle = np.arctan2(xx-cx, cy-yy)
    pole = (rr>radius*.32)&(rr<radius*.94)&(np.abs(angle)<.46)
    feather = np.asarray(Image.fromarray(np.uint8(pole*255)).filter(ImageFilter.GaussianBlur(3))).astype(float)/255
    # Reconstruct the small pointer sector from the original neighbouring
    # radial machining. Neutral boundary samples remove the painted violet bloom.
    sy = np.clip(np.rint(cy-rr*math.cos(.63)),0,original.height-1).astype(int)
    lx = np.clip(np.rint(cx-rr*math.sin(.63)),0,original.width-1).astype(int)
    rx = np.clip(np.rint(cx+rr*math.sin(.63)),0,original.width-1).astype(int)
    weight = np.clip((angle+.63)/1.26,0,1)[:, :, None]
    metal = raw[sy,lx,:3]*(1-weight)+raw[sy,rx,:3]*weight
    metal = np.repeat(metal.mean(2)[:, :, None],3,axis=2)
    clean[:, :, :3] = clean[:, :, :3]*(1-feather[:, :, None])+metal*feather[:, :, None]
    # Retain the pointer's actual violet pixels, including its soft bloom.
    alpha = np.clip((saturation-12)/65, 0, 1)*mask
    pointer = raw.copy(); pointer[:, :, 3] = np.rint(alpha*255).astype('uint8')
    pointer = Image.fromarray(pointer)
    if box == KNOBS['mix'][0]:
        # The concept poses Mix at 55%, with its marker about 10 degrees
        # clockwise of vertical. Canonical native rotation must start upright
        # around the measured face centre, not around that tilted marker.
        upright = pointer.rotate(10, center=(cx, cy), resample=Image.Resampling.BICUBIC)
        pointer.close()
        pointer = upright
    # Remove only the painted glow outside the body; tick marks and chrome stay.
    chroma = raw[:, :, :3].max(2).astype(int)-raw[:, :, :3].min(2)
    full = np.asarray(source.convert('RGBA'))
    if box == KNOBS['drive'][0]:
        theta = np.degrees(np.arctan2(yy-cy, xx-cx))%360
        clean = _small_knob_unlit_track(full, raw, clean, rr, theta, center)
    elif box == KNOBS['mix'][0]:
        theta = np.degrees(np.arctan2(yy-cy, xx-cx))%360
        clean = _small_knob_unlit_track(full, raw, clean, rr, theta, center,
                                       painted_end=(283, 298), outer_guard=(126, 140),
                                       protect_source_ticks=False)
    else:
        radial = np.arange(200)
        profiles = []
        for degrees in range(15, 81, 5):
            a = math.radians(degrees)
            profiles.append(full[np.rint(423+radial*np.sin(a)).astype(int),
                                 np.rint(247+radial*np.cos(a)).astype(int), :3])
        unlit = np.median(profiles, axis=0)
        radii = np.clip(np.rint(rr*111/radius), 0, 199).astype(int)
        ring = (rr > radius*.96) & (rr < radius*1.5) & (chroma > 20)
        clean[ring, :3] = unlit[radii[ring]]
    body = Image.fromarray(clean.clip(0, 255).astype('uint8'))
    travel = (np.degrees(np.arctan2(yy-cy, xx-cx))-135)%360
    sample_angle = np.radians(145+np.clip(travel/270, 0, 1)*195)
    sample_radius = rr*111/radius
    sample_x = np.rint(247+sample_radius*np.cos(sample_angle)).astype(int)
    sample_y = np.rint(423+sample_radius*np.sin(sample_angle)).astype(int)
    texture = full[sample_y.clip(0, full.shape[0]-1), sample_x.clip(0, full.shape[1]-1)].copy()
    texture_chroma = texture[:, :, :3].max(2).astype(float)-texture[:, :, :3].min(2)
    texture_alpha = np.clip((texture_chroma-16)/35, 0, 1)
    texture_alpha *= (rr>radius*1.02)&(rr<radius*1.49)
    return body, pointer, travel, texture, texture_alpha, (cx, cy)


def knob_frames(source, box, center, radius, bipolar=False):
    """Reference raster frames retained for baseline and artwork validation."""
    body, pointer, travel, texture, texture_alpha, (cx, cy) = _knob_source_parts(source, box, center, radius)
    tick_mask, tick_source = knob_tick_materials(source, box)
    try:
        for frame in range(FRAMES):
            value = frame/(FRAMES-1)
            pixels = texture.copy()
            selected = ((travel>=min(135,270*value))&(travel<max(135,270*value))) if bipolar else (travel<270*value)
            pixels[:, :, 3] = np.rint(255*texture_alpha*selected).astype('uint8')
            image = Image.alpha_composite(body, Image.fromarray(pixels))
            image = Image.alpha_composite(image, pointer.rotate(135-270*value, center=(cx, cy),
                                                                resample=Image.Resampling.BICUBIC))
            fitted = fit(image, box)
            fitted.paste(tick_source, (0, 0), tick_mask)
            yield fitted
    finally:
        tick_mask.close()
        tick_source.close()


def _pointer_center(box, center):
    """Native pixel pivot, shared by the pointer canvas and its panel bounds."""
    _, _, width, height = bounds(box)
    return (round((center[0]-box[0])*width/(box[2]-box[0])),
            round((center[1]-box[1])*height/(box[3]-box[1])))


def _canonical_pointer(pointer, box, center):
    """Keep all visible pointer pixels in the smallest centered square.

    Rotation is performed by the MPC, so the canonical pointer faces up. The
    even canvas has its pivot at an integer pixel coordinate. Only fully
    transparent border pixels are cropped; no resolution, colors or alpha
    values of the fitted visible pointer are reduced.
    """
    pointer = fit(pointer, box)
    alpha = np.asarray(pointer)[:, :, 3]
    yy, xx = np.where(alpha != 0)
    if not len(xx):
        raise ValueError('Concept pointer contains no visible pixels')
    cx, cy = _pointer_center(box, center)
    # One clear pixel also contains the resampler's edge at arbitrary angles.
    radius = max(1, math.ceil(float(np.max(np.hypot(xx-cx, yy-cy)))))+1
    image = Image.new('RGBA', (2*radius, 2*radius))
    crop = (int(xx.min()), int(yy.min()), int(xx.max()+1), int(yy.max()+1))
    image.paste(pointer.crop(crop), (radius+crop[0]-cx, radius+crop[1]-cy))
    # RGB in fully transparent pixels has no material/alpha information.
    pixels = np.asarray(image).copy()
    pixels[pixels[:, :, 3] == 0] = 0
    return Image.fromarray(pixels)


def knob_parts(source, box, center, radius, bipolar=False):
    """Return native static body, canonical pointer and 65 body/arc frames.

    Arc material is composited before fitting and the independent pointer is
    omitted. Original source scale strokes are restored after fitting so all
    values retain the same white ticks. The shared DSP Lab factorer owns
    temporal pixel runs; this module owns source materials and placement.
    """
    body, pointer, travel, texture, texture_alpha, _ = _knob_source_parts(source, box, center, radius)
    tick_mask, tick_source = knob_tick_materials(source, box)
    frames = []
    for frame in range(FRAMES):
        value = frame/(FRAMES-1)
        pixels = texture.copy()
        selected = ((travel>=min(135,270*value))&(travel<max(135,270*value))) if bipolar else (travel<270*value)
        pixels[:, :, 3] = np.rint(255*texture_alpha*selected).astype('uint8')
        fitted = fit(Image.alpha_composite(body, Image.fromarray(pixels)), box)
        fitted.paste(tick_source, (0, 0), tick_mask)
        frames.append(fitted)
    fitted_body = fit(body, box)
    fitted_body.paste(tick_source, (0, 0), tick_mask)
    tick_mask.close()
    tick_source.close()
    return fitted_body, _canonical_pointer(pointer, box, center), frames


def strip(path, images):
    images = list(images)
    image = Image.new('RGBA', (images[0].width, images[0].height*len(images)))
    for index, frame in enumerate(images):
        image.paste(frame, (0, index*frame.height))
    image.save(path, optimize=True)


def clean_readout(source, box):
    x0, y0, x1, y1 = box
    # Glass interior only: keep every pixel of the original bevel and frame.
    yy, xx = np.mgrid[:y1-y0, :x1-x0]
    edge = (np.abs(xx/(x1-x0-1)-.5)*2)**3
    bottom = (yy/(y1-y0-1))**2
    image = np.zeros((y1-y0, x1-x0, 4), dtype='uint8')
    image[:, :, 0] = 2+edge*2+bottom*2
    image[:, :, 1] = 8+edge*3+bottom*6
    image[:, :, 2] = 12+edge*4+bottom*9
    image[:, :, 3] = 255
    source.paste(Image.fromarray(image), (x0, y0))


def _selected_mode_image(source, name, original):
    """Return a native RGBA mode face using the complete Transpose ON body.

    The fitted 252-pixel face, bevel and glow are shared verbatim. Only its
    caption is removed; the destination's fitted caption foreground/shadow
    is composited over that common material. Wider existing touch rectangles
    receive one or two edge pixels of padding, without scaling the face or
    caption. Caption cores retain their original fitted source RGB values.
    The returned image is already native-sized and must not be fitted again.
    The caller owns and closes it. OFF images and Transpose ON stay original.
    """
    with source.crop(BUTTONS['transpose']).convert('RGBA') as crop:
        with fit(crop, BUTTONS['transpose']) as template:
            master = np.array(template)
    # Measured native caption footprint, including a safe margin around the
    # original TRANSPOSE shadow. Clean side samples continue each original
    # horizontal material row, preserving the face's vertical illumination.
    left, top, right, bottom = 44, 22, 211, 54
    yy, xx = np.mgrid[top:bottom, left:right]
    amount = np.clip((xx-36)/183, 0, 1)
    material_left = np.median(master[top:bottom,30:43,:3], axis=1)
    material_right = np.median(master[top:bottom,212:226,:3], axis=1)
    fill = (material_left[:,None,:]*(1-amount[:,:,None])+
            material_right[:,None,:]*amount[:,:,None])

    def ramp(values):
        t = np.clip(values, 0, 1)
        return t*t*(3-2*t)

    feather = (ramp((xx-left)/3)*ramp((right-1-xx)/3)*
               ramp((yy-top)/3)*ramp((bottom-1-yy)/3))
    master[top:bottom,left:right,:3] = np.rint(
        master[top:bottom,left:right,:3]*(1-feather[:,:,None])+
        fill*feather[:,:,None]).astype('uint8')

    with fit(original, BUTTONS[name]) as caption:
        raw = np.array(caption)
    padding = raw.shape[1]-master.shape[1]
    pixels = np.pad(master, ((0,0),(padding//2,padding-padding//2),(0,0)), mode='edge')
    rgb = raw[:, :, :3].astype('float64')
    luma = rgb.mean(2)
    neutral = (rgb.min(2)>85)&(rgb.max(2)-rgb.min(2)<40)
    area = np.zeros(neutral.shape, dtype=bool)
    area[24:53,45:raw.shape[1]-40] = True
    with Image.fromarray(np.uint8((neutral&area)*255)) as glyphs:
        with glyphs.filter(ImageFilter.MaxFilter(5)) as expanded:
            support = np.asarray(expanded).astype('float64')/255
    # Separate the original white lettering and dark shadow from its old
    # neutral face, so that face's chrome/background cannot leak into ON.
    rows = np.clip((np.arange(raw.shape[0])-22)/32, 0, 1)[:, None]
    background = luma[22][None,:]*(1-rows)+luma[54][None,:]*rows
    shadow = np.clip((background-luma)/np.maximum(background,1), 0, 1)*support
    foreground = np.clip((luma-background)/np.maximum(115-background,1), 0, 1)*support
    painted = pixels[:, :, :3].astype('float64')*(1-shadow[:,:,None])
    painted = painted*(1-foreground[:,:,None])+rgb*foreground[:,:,None]
    pixels[:, :, :3] = np.rint(np.clip(painted, 0, 255)).astype('uint8')
    return Image.fromarray(pixels)


def button_images(source, name, box):
    original = source.crop(box).convert('RGBA')
    off = desaturate_glow(original) if name in ('transpose', 'link') else original.copy()
    if name in ('transpose', 'link'):
        on = original
    elif name in ('quantize', 'robot'):
        return fit(off, box), _selected_mode_image(source, name, original)
    else:
        light = Image.new('RGBA', original.size)
        d = ImageDraw.Draw(light)
        d.ellipse((33, 25, 67, 59), fill=(181, 63, 255, 255))
        on = Image.alpha_composite(original, light.filter(ImageFilter.GaussianBlur(7)))
        on = Image.alpha_composite(on, light)
    return fit(off, box), fit(on, box)


def meter_materials(source, box):
    """Return full-footprint OFF and ON material for a logical meter box.

    Source-pixel cell bands retain the illustration's actual spacing. The
    second unlit gray cell and its gutter supply the complete OFF footprint,
    including the side bevel and the halo beyond the logical control. Rounded
    top/bottom caps keep their original luminance geometry without fixed glow.
    ON material retains the original full-width colored bevel and halo.
    The painted white cell is replaced with the adjacent cyan cell so only the
    independent live hold marker can draw a white peak indication.
    """
    name = next((name for name, logical in METERS.items() if logical == box), None)
    if name is None:
        raise ValueError('Unknown concept meter geometry')
    original = source.crop(METER_FOOTPRINTS[name]).convert('RGBA')
    # Measured gutter boundaries in the unchanged 406-pixel source strip.
    # There are 23 painted cells; animation still has its original 24 steps.
    edges = METER_CELL_EDGES
    off = original.copy()
    gray = original.crop((0, 20, original.width, 37))
    for top, bottom in zip(edges, edges[1:]):
        cell = gray.resize((original.width, bottom-top), Image.Resampling.LANCZOS)
        off.paste(cell, (0, top))
    # Preserve the rounded cap outlines and shading. Their original cyan/warm
    # casts belong to painted illumination, so they must not remain always on.
    dark = np.asarray(off).copy()
    for top, bottom in ((0, edges[0]), (edges[-1], off.height)):
        cap = dark[top:bottom, :, :3]
        luma = np.rint(cap @ np.array((.2126, .7152, .0722))).astype('uint8')
        dark[top:bottom, :, :3] = luma[:, :, None]
    off = Image.fromarray(dark)
    on = original.copy()
    # At full scale the formerly gray upper cells must illuminate as well.
    # Reuse the original yellow cell, including its bevel/gutter, rather than
    # tinting the gray artwork. The two existing yellow cells remain intact.
    yellow = original.crop((0, 88, original.width, 106))
    for top, bottom in zip(edges[:4], edges[1:5]):
        cell = yellow.resize((original.width, bottom-top), Image.Resampling.LANCZOS)
        on.paste(cell, (0, top))
    cyan = original.crop((0, 124, original.width, 142))
    on.paste(cyan, (0, 106))
    return off, on


def meter_lit_count(step):
    """Map a 25-state level to whole normal cells using round-half-up."""
    return (step*METER_NORMAL_CELLS+12)//24


def _meter_frame(off, on, name, step):
    """Fit whole normal cells while keeping the clip-only zone exactly OFF."""
    data = np.asarray(off).copy()
    count = meter_lit_count(step)
    if count:
        cutoff = METER_CELL_EDGES[len(METER_CELL_EDGES)-1-count]
        data[cutoff:] = np.asarray(on)[cutoff:]
    footprint = METER_FOOTPRINTS[name]
    frame = fit(Image.fromarray(data), footprint)
    base = fit(off, footprint)
    pixels = np.asarray(frame).copy()
    native_zero = METER_ZERO_Y-bounds(footprint)[1]
    # Fitting a lit cell can ring across its source cutoff. The complete
    # native clip zone stays OFF at every ordinary level, including .999.
    pixels[:native_zero] = np.asarray(base)[:native_zero]
    frame.close()
    base.close()
    return Image.fromarray(pixels)


def meter_frames(source, box):
    """Yield 25 whole-cell states below the tick-aligned 0 dBFS boundary.

    The first two painted cells are clip-only. The remaining 21 cells retain
    their original artwork and spacing; 25 level states reuse whole rows.
    """
    name = next((name for name, logical in METERS.items() if logical == box), None)
    if name is None:
        raise ValueError('Unknown concept meter geometry')
    off, on = meter_materials(source, box)
    try:
        for step in range(25):
            yield _meter_frame(off, on, name, step)
    finally:
        off.close()
        on.close()


def meter_reveal_image(source, name):
    """Return an owned normal-ON crop and its absolute native pixel bounds.

    The opaque RGBA crop is taken from reference state 24, starting at the
    measured 0 dBFS boundary. Native slider reveal can therefore animate the
    original cell material without touching the two clip-only cells. Reveal
    is continuous and can expose a partial boundary cell; ``meter_frames``
    retains the 25 whole-cell reference states. The caller closes the image.
    """
    if name not in METERS:
        raise ValueError('Unknown concept meter: '+str(name))
    footprint = bounds(METER_FOOTPRINTS[name])
    off, on = meter_materials(source, METERS[name])
    normal = None
    try:
        normal = _meter_frame(off, on, name, 24)
        top = METER_ZERO_Y-footprint[1]
        image = normal.crop((0, top, footprint[2], footprint[3]))
        return image, [footprint[0], METER_ZERO_Y, footprint[2], footprint[3]-top]
    finally:
        off.close()
        on.close()
        if normal is not None:
            normal.close()


def meter_clip_image(source, name):
    """Return a red two-cell clip difference and footprint-local bounds.

    Preserve the original illuminated cells' material above the original top
    tick, changing their yellow hue to red. Compare against ordinary frame24,
    whose two clip cells stay OFF. Fitted rows at/below 0 dBFS remain exactly
    ordinary frame24; clip glow cannot cross that measured native boundary.
    """
    off, on = meter_materials(source, METERS[name])
    pixels = np.asarray(on).copy()
    rgb = pixels[:METER_ZERO_SOURCE_Y, :, :3].astype('int16')
    warm = np.minimum(rgb[:, :, 0], rgb[:, :, 1]) > rgb[:, :, 2]
    red = rgb.copy()
    red[:, :, 0] = np.maximum(rgb[:, :, 0], rgb[:, :, 1])
    red[:, :, 1] = np.rint(rgb[:, :, 2] + .1*(rgb[:, :, 1]-rgb[:, :, 2])).astype('int16')
    pixels[:METER_ZERO_SOURCE_Y, :, :3][warm] = red[warm].clip(0, 255).astype('uint8')
    normal = _meter_frame(off, on, name, 24)
    colored = fit(Image.fromarray(pixels), METER_FOOTPRINTS[name])
    before, after = np.asarray(normal), np.asarray(colored).copy()
    native_zero = METER_ZERO_Y-bounds(METER_FOOTPRINTS[name])[1]
    after[native_zero:] = before[native_zero:]
    changed = np.any(before != after, axis=2)
    yy, xx = np.where(changed)
    left, top, right, bottom = int(xx.min()), int(yy.min()), int(xx.max()+1), int(yy.max()+1)
    patch = after[top:bottom, left:right].copy()
    patch[~changed[top:bottom, left:right]] = 0
    for image in (off, on, normal, colored):
        image.close()
    return Image.fromarray(patch), [left, top, right-left, bottom-top]


def meter_hold_geometry(name):
    """Return a native marker width and 24 positions inside painted cell faces.

    The original source faces occupy x [1510, 1532) and [1689, 1711), excluding
    the dark side bevels. A three-native-pixel marker is centered vertically in
    a physical source cell band below 0 dBFS. The 24 nonzero hold states follow
    the same rounded whole-cell count as the level display and map to its 21
    normal painted rows. Repeated positions preserve all state bindings
    without entering either clip-only row. Marker color and hold behavior
    stay fixed.
    """
    left, right = {'meter-left': (1510, 1532),
                   'meter-right': (1689, 1711)}[name]
    x, _, width, _ = bounds((left, 0, right, 1))
    source_y = METERS[name][1]
    positions = []
    for index in range(1, 25):
        row = len(METER_CELL_EDGES)-1-meter_lit_count(index)
        top, bottom = METER_CELL_EDGES[row:row+2]
        y = round((source_y+(top+bottom)/2)*SIZE[1]/887-1.5)
        positions.append({'index': index, 'bounds': [x, y, width, 3]})
    return width, positions


def meter_hold_image(name):
    """Return the owned original RGBA marker raster for reference checks.

    Production draws this material as a native Meter cap; no separate marker
    PNG is exported. Width follows the concept's fitted cell face; height is
    three native pixels. The caller closes the returned image.
    """
    width, _ = meter_hold_geometry(name)
    return Image.new('RGBA', (width, 3), METER_HOLD_RGBA)


def _fader_source_parts(source):
    original = source.crop(FADER).convert('RGBA')
    # The cap covers a regular dark rail and ticks. Recover that local rail from
    # the unobstructed portion immediately below it, at the same x coordinates.
    clean = original.copy()
    old = (8, 87, 85, 181)
    patch = original.crop((old[0], 207, old[2], 207+old[3]-old[1]))
    clean.paste(patch, (old[0], old[1]))
    cap = original.crop((8, 87, 85, 181))
    return clean, cap


def fader_frames(source):
    """Reference raster frames retained for baseline and material validation."""
    clean, cap = _fader_source_parts(source)
    original = clean
    for step in range(FADER_FRAMES):
        image = clean.copy()
        top = round((original.height-cap.height)*(1-step/(FADER_FRAMES-1)))
        image.paste(cap, (8, top))
        yield fit(image, FADER)


def fader_parts(source):
    """Return the recovered static rail and one native-size original cap."""
    clean, cap = _fader_source_parts(source)
    width, height = bounds(FADER)[2:]
    cap_size = (round(cap.width*width/clean.width), round(cap.height*height/clean.height))
    return fit(clean, FADER), cap.resize(cap_size, Image.Resampling.LANCZOS)


def build():
    """Export the concept as shared bitmaps and native moving components.

    DSP Lab factors exact opaque knob frames into temporal interval patches.
    Meters reuse one full-ON normal crop with native continuous reveal. This
    adapter owns the concept's layout, image names, native decomposition and
    cache budgets; resolution, color depth and PNG encoding are unchanged.
    Whole-cell meter reference frames remain available through meter_frames.
    """
    from dsp_lab.images import factor_opaque_frames

    target = PROJECT/'skins'
    if target.exists():
        shutil.rmtree(target)  # Generated output only; SOURCE remains unchanged.
    target.mkdir(parents=True, exist_ok=True)
    source = Image.open(SOURCE).convert('RGBA')
    if source.size != (1774, 887):
        raise ValueError('Unexpected concept dimensions: '+str(source.size))
    background = source.copy()
    apply_header_branding(background)
    for box in READOUTS.values():
        clean_readout(background, box)
    background = background.resize(SIZE, Image.Resampling.LANCZOS)
    layout = {'size': SIZE, 'frames': FRAMES, 'fader_frames': FADER_FRAMES, 'knobs': {}, 'readouts': {}, 'buttons': {}, 'meters': {},
              'fader': bounds(FADER), 'source_sha256': hashlib.sha256(SOURCE.read_bytes()).hexdigest(),
              'layers': {}, 'pointers': {}, 'button_lights': {}, 'holds': {}, 'meter_footprints': {}, 'clips': {},
              'meter_reveals': {},
              'touch_images': {},
              'meter_scale': {'zero_y': METER_ZERO_Y, 'clip_cells': METER_CLIP_CELLS,
                              'normal_cells': METER_NORMAL_CELLS, 'labels': list(METER_SCALE_LABELS)}}
    bitmaps, names = {}, {}

    def save_bitmap(image, preferred=None):
        # Image naming/cross-control aliasing is skin policy. The shared
        # factorer already owns pixel-run and per-sequence deduplication.
        digest = hashlib.sha256(struct.pack('>II', *image.size)+image.tobytes()).hexdigest()
        if digest in bitmaps:
            return bitmaps[digest]
        name = preferred or ('layer-'+digest[:20]+'.png')
        if name in names and names[name] != digest:
            raise ValueError('Generated bitmap name collision: '+name)
        image.save(target/name)  # Existing PNG codec defaults; no quality knob.
        names[name] = digest
        bitmaps[digest] = name
        return name

    def factor(name, frames, base_index, box, budget):
        x, y, _, _ = box
        try:
            with factor_opaque_frames(frames, base=frames[base_index], max_output_pixels=budget) as layers:
                background.paste(layers.base, (x, y))
                images = [save_bitmap(image) for image in layers.assets]
                patches = []
                for placement in layers.placements:
                    image = layers.assets[placement.asset_id]
                    patches.append({'image': images[placement.asset_id],
                        'bounds': [x+placement.x, y+placement.y, image.width, image.height],
                        'first': placement.first, 'last': placement.last})
                layout['layers'][name] = {'frames': layers.frame_count, 'base_index': base_index, 'patches': patches}
        finally:
            for frame in frames:
                frame.close()

    def visible_arc_frames(frames, base_index, rect):
        """Remove pixels hidden by the later opaque button artwork.

        Reference extraction remains untouched. Only production copies replace
        occluded pixels with their base values, since neither button state can
        reveal them. Baking OFF buttons after the knob bases preserves the
        original scene ordering without storing duplicate button backgrounds.
        """
        x, y, width, height = rect
        occlusions = []
        for button in BUTTONS.values():
            bx, by, bw, bh = bounds(button)
            left, top = max(x, bx), max(y, by)
            right, bottom = min(x+width, bx+bw), min(y+height, by+bh)
            if right > left and bottom > top:
                occlusions.append([left, top, right-left, bottom-top])
        if not occlusions:
            return frames, occlusions
        base = frames[base_index]
        copies = []
        for frame in frames:
            image = frame.copy()
            for left, top, w, h in occlusions:
                region = (left-x, top-y, left-x+w, top-y+h)
                image.paste(base.crop(region), region[:2])
            copies.append(image)
        for frame in frames:
            frame.close()
        return copies, occlusions

    for name, (box, center, radius) in KNOBS.items():
        rect = bounds(box)
        body, pointer, frames = knob_parts(source, box, center, radius, bipolar=name in ('pitch', 'formant'))
        base_index = FRAMES//2 if name in ('pitch', 'formant') else 0
        frames, occlusions = visible_arc_frames(frames, base_index, rect)
        factor(name, frames, base_index, rect, 500_000)
        layout['layers'][name]['occlusions'] = occlusions
        cx, cy = _pointer_center(box, center)
        layout['pointers'][name] = {'image': save_bitmap(pointer, name+'-pointer.png'),
            'bounds': [rect[0]+cx-pointer.width//2, rect[1]+cy-pointer.height//2, pointer.width, pointer.height]}
        layout['knobs'][name] = rect
        body.close()
        pointer.close()
    for name, box in READOUTS.items():
        layout['readouts'][name] = bounds(box)
    for name, box in BUTTONS.items():
        off, on = button_images(source, name, box)
        x, y, _, _ = rect = bounds(box)
        background.paste(off, (x, y))
        before, after = np.asarray(off), np.asarray(on)
        changed = np.any(before != after, axis=2)
        yy, xx = np.where(changed)
        if len(xx):
            left, top, right, bottom = int(xx.min()), int(yy.min()), int(xx.max()+1), int(yy.max()+1)
            pixels = after[top:bottom, left:right].copy()
            pixels[~changed[top:bottom, left:right]] = 0
            light = Image.fromarray(pixels)
            layout['button_lights'][name] = {'image': save_bitmap(light),
                'bounds': [x+left, y+top, right-left, bottom-top]}
            light.close()
        layout['buttons'][name] = rect
        off.close()
        on.close()
    for name, box in METERS.items():
        rect = bounds(box)
        layout['meters'][name] = rect
        footprint = bounds(METER_FOOTPRINTS[name])
        layout['meter_footprints'][name] = footprint
        # Keep the exact neutral OFF panel once. The native slider reveals one
        # opaque full-normal crop instead of relying on visibility updates for
        # temporal meter patches; no meter animation atlas is exported.
        off, on = meter_materials(source, box)
        base = None
        try:
            base = _meter_frame(off, on, name, 0)
            background.paste(base, footprint[:2])
        finally:
            off.close()
            on.close()
            if base is not None:
                base.close()
        reveal, reveal_box = meter_reveal_image(source, name)
        layout['meter_reveals'][name] = {'image': save_bitmap(reveal, name+'-normal-on.png'),
                                        'bounds': reveal_box}
        reveal.close()
        clip, clip_box = meter_clip_image(source, name)
        layout['clips'][name] = {'image': save_bitmap(clip),
            'bounds': [footprint[0]+clip_box[0], footprint[1]+clip_box[1], clip_box[2], clip_box[3]]}
        clip.close()
        width, positions = meter_hold_geometry(name)
        red, green, blue, alpha = METER_HOLD_RGBA
        layout['holds'][name] = {'size': [width, 3],
            'colour': '%02x%02x%02x%02x' % (alpha, red, green, blue), 'positions': positions}
    font = ImageFont.truetype(str(ROOT/'mpc-skin/fonts/Roboto.ttf'), 10)
    draw = ImageDraw.Draw(background)
    for label in METER_SCALE_LABELS:
        x, y, width, height = label['bounds']
        draw.text((x+width/2, y+height/2), label['text'], font=font,
                  fill=(200, 202, 203, 255), anchor='mm')
    rail, cap = fader_parts(source)
    background.paste(rail, bounds(FADER)[:2])
    layout['fader_thumb'] = {'image': save_bitmap(cap, 'output-cap.png'),
                             'bounds': list(bounds(FADER)), 'size': list(cap.size)}
    rail.close()
    cap.close()
    for name, box in [('previous', (524, 781, 591, 859)), ('next', (1097, 781, 1170, 859))]:
        # These arrows never change appearance; their touch targets remain in
        # the generated TUI while their artwork lives once in the panel.
        arrow = fit(source.crop(box), box)
        background.paste(arrow, bounds(box)[:2])
        arrow.close()
        layout['buttons'][name] = bounds(box)
    # Hardware button images use their native coverage. Fully transparent 1x1
    # artwork is retained below for non-touch widgets; actual buttons receive
    # full-target alpha3 images. The three adjacent modes share one image at
    # their maximum dimensions, clipped by each existing button's bounds.
    modes = ('transpose', 'quantize', 'robot')
    mode_size = tuple(max(layout['buttons'][name][axis] for name in modes) for axis in (2, 3))
    for name in ('link', 'bypass', *modes, 'previous', 'next'):
        size = mode_size if name in modes else layout['buttons'][name][2:]
        touch = Image.new('RGBA', size, (0, 0, 0, 3))
        filename = 'touch-mode.png' if name in modes else 'touch-'+name+'.png'
        layout['touch_images'][name] = save_bitmap(touch, filename)
        touch.close()
    Image.new('RGBA', (1, 1)).save(target/'hit.png')
    # Export the generated Live face at native widget size. Its artwork matches
    # Bypass; runtime boolean state reuses Bypass's existing LED/glow layer.
    with Image.open(ROOT/'mpc-skin/assets/live-button.png') as live:
        live = live.convert('RGBA')
        solid = live.getchannel('A').point(lambda alpha: 255 if alpha >= 32 else 0)
        face = live.crop(solid.getbbox()).resize((116, 44), Image.Resampling.LANCZOS)
        face.save(target/'live-button.png')
    with Image.open(target/layout['button_lights']['bypass']['image']) as light:
        light.resize((34, 36), Image.Resampling.LANCZOS).save(target/'live-indicator.png')
    layout['live_button'] = {'image': 'live-button.png', 'bounds': [220, 558, 116, 44],
                           'indicator_image': 'live-indicator.png',
                           'indicator_bounds': [229, 562, 34, 36]}
    background.save(target/'concept-panel.png')
    (target/'concept-layout.json').write_text(json.dumps(layout, indent=2)+'\n')
    images = []
    for path in sorted(target.glob('*.png')):
        with Image.open(path) as image:
            images.append({'filename': path.name, 'width': image.width, 'height': image.height,
                           'rgba_bytes': image.width*image.height*4, 'file_bytes': path.stat().st_size})
    totals = {'images': len(images), 'rgba_bytes': sum(image['rgba_bytes'] for image in images),
              'file_bytes': sum(image['file_bytes'] for image in images)}
    inventory = {'schema': 'voxshift-ui-image-cache-v1', 'source_sha256': layout['source_sha256'],
        'generator_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        'settings': {'panel_size': list(SIZE), 'pixel_format': 'RGBA8', 'arc_frames': FRAMES,
                     'meter_reference_frames': 25, 'meter': 'native continuous reveal of normal ON artwork',
                     'pointer': 'native continuous rotation of original pointer',
                     'fader': 'native track and original cap', 'png': 'Pillow defaults',
                     'pillow_version': PILLOW_VERSION, 'numpy_version': np.__version__,
                     'factoring': 'dsp_lab.images.factor_opaque_frames'},
        'baseline_rgba_bytes': BASELINE_RGBA_BYTES, 'expected_decoded_limit_bytes': MAX_RGBA_BYTES,
        'expected_file_limit_bytes': MAX_PNG_BYTES, 'images': images, 'totals': totals,
        'budgets_met': totals['rgba_bytes'] <= MAX_RGBA_BYTES and totals['file_bytes'] <= MAX_PNG_BYTES}
    (target/'image-cache.json').write_text(json.dumps(inventory, indent=2)+'\n')
    print('Generated concept-derived native controls and exact temporal layers at 1280 x 628')
    print('Image cache: %d PNG bytes, %d decoded RGBA bytes; budgets %s' %
          (totals['file_bytes'], totals['rgba_bytes'], 'met' if inventory['budgets_met'] else 'exceeded'))
    return layout


if __name__ == '__main__':
    build()
