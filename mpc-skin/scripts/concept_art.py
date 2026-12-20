#!/usr/bin/env python3
"""Slice the owner's original concept and build live-control atlases.

The owner explicitly requested scripted slicing to preserve the original art.
Coordinates are measured in the original 1774x887 concept, then fitted to MPC.
"""
import hashlib
import json
import math
from pathlib import Path
import shutil

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parents[2]
PROJECT = ROOT/'plugins/VoxShift'
SOURCE = ROOT/'mpc-skin/artwork-input/concept.png'
SIZE = (1280, 628)
FRAMES = 65
FADER_FRAMES = 49
KNOBS = {
    'pitch': ((78, 259, 416, 540), (247, 423), 111),
    'formant': ((503, 259, 847, 540), (674, 423), 111),
    'drive': ((885, 279, 1133, 530), (1008, 423), 96),
    'mix': ((1206, 279, 1455, 530), (1329, 423), 96),
}
READOUTS = {'Pitch': (137, 202, 363, 245), 'Formant': (568, 202, 790, 245),
            'Drive': (937, 212, 1107, 250), 'Mix': (1234, 212, 1407, 250),
            'Output': (1526, 232, 1697, 265), 'Preset': (594, 795, 1096, 842)}
BUTTONS = {'link': (410, 359, 513, 495), 'bypass': (53, 779, 288, 858),
           'transpose': (349, 622, 699, 727), 'quantize': (699, 622, 1053, 727),
           'robot': (1053, 622, 1406, 727)}
METERS = {'meter-left': (1504, 299, 1540, 705), 'meter-right': (1676, 299, 1713, 705)}
FADER = (1564, 297, 1657, 707)


def bounds(box):
    x0, y0, x1, y1 = box
    a, b, c, d = (round(x0*SIZE[0]/1774), round(y0*SIZE[1]/887),
                  round(x1*SIZE[0]/1774), round(y1*SIZE[1]/887))
    return (a, b, c-a, d-b)


def fit(image, box):
    return image.resize(bounds(box)[2:], Image.Resampling.LANCZOS)


def desaturate_glow(image):
    a = np.asarray(image).astype('float32')
    chroma = a[:, :, :3].max(2)-a[:, :, :3].min(2)
    purple = ((a[:, :, 2]-a[:, :, 1] > 18) & (chroma > 25))
    grey = a[:, :, :3].mean(2)*.60
    a[purple, :3] = np.repeat(grey[purple, None], 3, axis=1)
    return Image.fromarray(a.clip(0, 255).astype('uint8'))


def knob_frames(source, box, center, radius, bipolar=False):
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
    # Remove only the painted glow outside the body; tick marks and chrome stay.
    chroma = raw[:, :, :3].max(2).astype(int)-raw[:, :, :3].min(2)
    full = np.asarray(source.convert('RGBA'))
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
    for frame in range(FRAMES):
        value = frame/(FRAMES-1)
        pixels = texture.copy()
        selected = ((travel>=min(135,270*value))&(travel<max(135,270*value))) if bipolar else (travel<270*value)
        pixels[:, :, 3] = np.rint(255*texture_alpha*selected).astype('uint8')
        image = Image.alpha_composite(body, Image.fromarray(pixels))
        image = Image.alpha_composite(image, pointer.rotate(135-270*value, center=(cx, cy),
                                                            resample=Image.Resampling.BICUBIC))
        yield fit(image, box)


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


def button_images(source, name, box):
    original = source.crop(box).convert('RGBA')
    off = desaturate_glow(original) if name in ('transpose', 'link') else original.copy()
    if name in ('transpose', 'link'):
        on = original
    else:
        light = Image.new('RGBA', original.size)
        d = ImageDraw.Draw(light)
        if name == 'bypass':
            d.ellipse((33, 25, 67, 59), fill=(181, 63, 255, 255))
        else:
            d.rounded_rectangle((10, 14, original.width-10, original.height-16), radius=18,
                                outline=(194, 72, 255, 255), width=3)
        on = Image.alpha_composite(original, light.filter(ImageFilter.GaussianBlur(7)))
        on = Image.alpha_composite(on, light)
    return fit(off, box), fit(on, box)


def meter_frames(source, box):
    original = source.crop(box).convert('RGBA')
    raw = np.asarray(original).copy()
    # Remove the artwork's fixed white peak-hold marker; a separate live hold
    # strip follows Hold/Parameter on the MPC instead.
    pale = (raw[:, :, 0] > 100) & (raw[:, :, 1] > 140) & (raw[:, :, 2] > 120)
    brightness = raw[:, :, 1].copy()
    raw[pale, 0] = (brightness[pale]*.05).astype('uint8')
    raw[pale, 2] = brightness[pale]
    yy, xx = np.mgrid[:original.height,:original.width]
    top_cells = (yy<55)&(xx>4)&(xx<original.width-5)&(raw[:,:,:3].mean(2)>28)
    strength = np.clip(raw[:,:,:3].mean(2)/55,0,1.2)
    raw[top_cells,:3] = (strength[top_cells,None]*np.array([225,235,28])).clip(0,255).astype('uint8')
    # Existing cyan/yellow segments provide their original bevel and glow.
    lit = ((raw[:, :, :3].max(2).astype(int)-raw[:, :, :3].min(2) > 25)
           | (raw[:, :, :3].min(2) > 85))
    dark = raw.copy()
    grey = raw[:, :, :3].mean(2)*.12
    dark[lit, :3] = np.repeat(grey[lit, None], 3, axis=1)
    dark[:55] = np.asarray(original)[:55]
    for step in range(25):
        data = dark.copy()
        cutoff = round(original.height*(1-step/24))
        data[cutoff:] = raw[cutoff:]
        yield fit(Image.fromarray(data), box)


def fader_frames(source):
    original = source.crop(FADER).convert('RGBA')
    # The cap covers a regular dark rail and ticks. Recover that local rail from
    # the unobstructed portion immediately below it, at the same x coordinates.
    clean = original.copy()
    old = (8, 87, 85, 181)
    patch = original.crop((old[0], 207, old[2], 207+old[3]-old[1]))
    clean.paste(patch, (old[0], old[1]))
    cap = original.crop((8, 87, 85, 181))
    for step in range(FADER_FRAMES):
        image = clean.copy()
        top = round((original.height-cap.height)*(1-step/(FADER_FRAMES-1)))
        image.paste(cap, (8, top))
        yield fit(image, FADER)


def build():
    target = PROJECT/'skins'
    if target.exists():
        shutil.rmtree(target)  # generated output only; the source art lives in docs/images
    target.mkdir(parents=True, exist_ok=True)
    source = Image.open(SOURCE).convert('RGBA')
    if source.size != (1774, 887):
        raise ValueError('Unexpected concept dimensions: '+str(source.size))
    background = source.copy()
    for box in READOUTS.values():
        clean_readout(background, box)
    background.resize(SIZE, Image.Resampling.LANCZOS).save(target/'concept-panel.png')
    layout = {'size': SIZE, 'frames': FRAMES, 'fader_frames': FADER_FRAMES, 'knobs': {}, 'readouts': {}, 'buttons': {}, 'meters': {},
              'fader': bounds(FADER), 'source_sha256': hashlib.sha256(SOURCE.read_bytes()).hexdigest()}
    for name, (box, center, radius) in KNOBS.items():
        strip(target/(name+'.png'), knob_frames(source, box, center, radius,bipolar=name in ('pitch','formant')))
        layout['knobs'][name] = bounds(box)
    for name, box in READOUTS.items():
        layout['readouts'][name] = bounds(box)
    for name, box in BUTTONS.items():
        off, on = button_images(source, name, box)
        off.save(target/(name+'-off.png'));on.save(target/(name+'-on.png'))
        layout['buttons'][name] = bounds(box)
    for name, box in METERS.items():
        strip(target/(name+'.png'), meter_frames(source, box))
        layout['meters'][name] = bounds(box)
        frames = []
        w, h = bounds(box)[2:]
        for level in range(25):
            image = Image.new('RGBA', (w, h))
            if level:
                y = round((h-4)*(1-level/24))
                ImageDraw.Draw(image).rectangle((5, y, w-6, y+2), fill=(220, 255, 250, 230))
            frames.append(image)
        strip(target/(name+'-hold.png'), frames)
    strip(target/'output-fader.png', fader_frames(source))
    for name, box in [('previous', (524, 781, 591, 859)), ('next', (1097, 781, 1170, 859))]:
        fit(source.crop(box), box).save(target/(name+'.png'))
        layout['buttons'][name] = bounds(box)
    Image.new('RGBA', (1, 1)).save(target/'hit.png')
    (target/'concept-layout.json').write_text(json.dumps(layout, indent=2)+'\n')
    print('Generated concept-derived control atlases at 1280 x 628')
    return layout


if __name__ == '__main__':
    build()
