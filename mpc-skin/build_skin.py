#!/usr/bin/env python3
"""Build the supplied FreqHeads design as live MPC controls, not a flat screenshot."""
import argparse
from functools import lru_cache
import json
import math
from pathlib import Path
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parent
PROJECT = ROOT / 'plugins/Fatstack'
SKINS = PROJECT / 'skins'
ARTWORK = ROOT / 'artwork-input/freqheads'
# Retain the original 65 endpoint-inclusive meter states using native LED
# visibility thresholds. No full-frame meter images are shipped.
METER_STATES = 65
CANVAS = (1280, 628)
BACKGROUND = 'artwork-background.png'
OUTPUT_MIN_DB, OUTPUT_MAX_DB = -24, 12
OUTPUT_UNITY = -OUTPUT_MIN_DB / (OUTPUT_MAX_DB - OUTPUT_MIN_DB)
OUTPUT_BOUNDS = (1130, 218, 148, 230)
OUTPUT_THUMB_HEIGHT, OUTPUT_TRAVEL = 38, 192
KNOB_SIZE = 244
MAIN_KNOBS = ((206, 'GAIN', 3, True), (470, 'FATNESS', 1, False), (729, 'COLOR', 2, False))
MAIN_Y = 185
METER_MIN_DB, METER_MAX_DB = -60, 6
METER_TICKS_DB = (-60, -48, -36, -24, -18, -12, -6, 0, 6)
METER_BARS, METER_BAR_STEP, METER_SIZE, METER_Y = 32, 7, (24, 226), 244
METER_TICK_STEP = 27
METERS = ((90, 7), (129, 8), (1058, 9), (1093, 10))
OS_BOUNDS = (326, 535, 184, 59)
AUTO_BOUNDS = (783, 542, 85, 44)
MIX_BOUNDS = (1062, 540, 161, 49)
POPUP_X, POPUP_Y = 320, 262
POPUP_SIZE = (204, 260)
MENU_ROW_SIZE = (184, 44)
MIX_POPUP_X, MIX_POPUP_Y = 810, 322
MIX_POPUP_SIZE = (420, 200)
MIX_SLIDER_SIZE = (372, 44)
YELLOW = (255, 237, 0, 255)
RED = (255, 35, 25, 255)


def font(size):
    return ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial Bold.ttf', size)


@lru_cache(maxsize=1)
def knob_body():
    # Asset slicing only: imagegen supplied the transparent isolated face.
    source = Image.open(ARTWORK/'knob-face.png').convert('RGBA')
    return source.crop((365, 110, 1163, 908)).resize((522, 522), Image.Resampling.LANCZOS)


def knob_background():
    """Shared static metal face and unlit purple ring."""
    # Supersample the native graphics to keep circles and diagonals smooth.
    scale = 3
    size = KNOB_SIZE*scale
    c = size/2
    image = Image.new('RGBA', (size, size))
    glow = Image.new('RGBA', image.size)
    gd = ImageDraw.Draw(glow)
    gd.arc((c-111*scale, c-111*scale, c+111*scale, c+111*scale), 135, 405,
           fill=(154, 21, 225, 100), width=15*scale)
    image.alpha_composite(glow.filter(ImageFilter.GaussianBlur(4*scale)))
    draw = ImageDraw.Draw(image)
    def arc(radius, start, stop, color, width):
        draw.arc((c-radius*scale, c-radius*scale, c+radius*scale, c+radius*scale), start, stop,
                 fill=color, width=width*scale)
    arc(118, 135, 405, (168, 84, 183, 255), 2)
    arc(115, 135, 405, (31, 9, 39, 255), 17)
    arc(112, 135, 405, (129, 35, 177, 255), 12)
    for angle in np.arange(137, 405, 9):
        a = math.radians(angle)
        draw.line((c+101*scale*math.cos(a), c+101*scale*math.sin(a),
                   c+115*scale*math.cos(a), c+115*scale*math.sin(a)), fill=(23, 5, 31, 255), width=2*scale)
    image.alpha_composite(knob_body(), (105, 105))
    return image.resize((KNOB_SIZE, KNOB_SIZE), Image.Resampling.LANCZOS)


def knob_pointer():
    # Native RotatingImage rotates a pointer authored at twelve o'clock.
    scale = 3
    image = Image.new('RGBA', (KNOB_SIZE*scale, KNOB_SIZE*scale))
    draw = ImageDraw.Draw(image)
    c = KNOB_SIZE*scale/2
    start, stop = (c, c-36*scale), (c, c-79*scale)
    draw.line((start, stop), fill=(13, 12, 17, 240), width=9*scale)
    draw.line((start, stop), fill=(212, 211, 221, 255), width=6*scale)
    draw.line((start, stop), fill='white', width=3*scale)
    for x, y in (start, stop):
        draw.ellipse((x-2*scale, y-2*scale, x+2*scale, y+2*scale), fill='white')
    return image.resize((KNOB_SIZE, KNOB_SIZE), Image.Resampling.LANCZOS)


def knob_frame(value, bipolar=False):
    """Illustration of the native rotating pointer and single-colour HaloDisplay.

    This asset composition is not a capture of the MPC's renderer.
    """
    image = knob_background()
    image.alpha_composite(knob_pointer().rotate(135-270*value, Image.Resampling.BICUBIC))
    if value > 0:
        ImageDraw.Draw(image).arc((10, 10, 234, 234), 135, 135+270*value,
                                 fill=YELLOW, width=12)
    return image


def meter_frame(value, clipped=False):
    image = Image.new('RGBA', METER_SIZE, (8, 9, 8, 255))
    draw = ImageDraw.Draw(image)
    level = METER_MIN_DB + (METER_MAX_DB-METER_MIN_DB)*value
    positions = np.linspace(0, 1, len(METER_TICKS_DB))
    visual = float(np.interp(level, METER_TICKS_DB, positions))
    lit_count = min(METER_BARS, max(0, int(math.floor(visual*METER_BARS+.5))))
    for step in range(METER_BARS):
        y = (METER_BARS-1-step)*METER_BAR_STEP+1
        db = float(np.interp((step+1)/METER_BARS, positions, METER_TICKS_DB))
        lit = step < lit_count or (clipped and db == 0)
        if not lit:
            color = (25, 27, 22, 255)
        elif clipped and db >= 0:
            color = RED
        else:
            # Green through yellow; an overload changes only the >=0 dB cells.
            t = np.clip((step-9)/10, 0, 1)
            color = (round(26+229*t), 255 if step < 26 else 237, 0, 255)
        draw.rectangle((1, y, 22, y+4), fill=color)
    return image


def meter_scale():
    image = Image.new('RGBA', (43, 240))
    draw = ImageDraw.Draw(image)
    for index, tick in enumerate(METER_TICKS_DB):
        y = 223 - index*METER_TICK_STEP
        draw.text((40, y), f'+{tick}' if tick > 0 else str(tick), font=font(16), anchor='rm',
                  fill=(255, 90, 80) if tick > 0 else 'white', stroke_width=1, stroke_fill='black')
    return image


def output_track():
    image = Image.new('RGBA', OUTPUT_BOUNDS[2:])
    draw = ImageDraw.Draw(image)
    center = OUTPUT_THUMB_HEIGHT//2
    draw.rounded_rectangle((38, 1, 62, image.height-2), 12, fill=(8, 5, 12, 255), outline=(175, 119, 187, 255), width=2)
    draw.rounded_rectangle((44, 7, 56, image.height-9), 6, fill=(24, 8, 33, 255), outline=(66, 35, 80, 255), width=1)
    # Unnumbered reference-style guide marks use the OUT meter's exact rows.
    # The -60 row is below the physical fader, beside its readout, so it is
    # outside this rail. These are shared visual guides, not a gain scale:
    # the live dB readout remains the authoritative Output-gain indication.
    meter_rows = [METER_Y-3+223-index*METER_TICK_STEP for index in range(len(METER_TICKS_DB))]
    for global_y in sorted(meter_rows):
        y = global_y-OUTPUT_BOUNDS[1]
        if center <= y < image.height-2:
            draw.line((12, y, 27, y), fill=(190, 153, 205, 255), width=2)
            draw.line((75, y, 90, y), fill=(218, 190, 228, 255), width=2)
    return image


def output_thumb():
    center = OUTPUT_THUMB_HEIGHT//2
    thumb = Image.new('RGBA', (54, OUTPUT_THUMB_HEIGHT))
    td = ImageDraw.Draw(thumb)
    td.rounded_rectangle((0, 0, 53, OUTPUT_THUMB_HEIGHT-1), 12, fill=(48, 35, 58, 255))
    for y in range(2, OUTPUT_THUMB_HEIGHT-2):
        shade = round(np.interp(y, [2, 8, 17, 24, 35], [212, 161, 62, 43, 66]))
        td.line((3, y, 50, y), fill=(shade, max(0, shade-8), min(255, shade+9), 255))
    td.rounded_rectangle((1, 1, 52, OUTPUT_THUMB_HEIGHT-2), 10, outline=(152, 131, 161, 255), width=2)
    td.rounded_rectangle((4, center-4, 49, center+4), 4, fill=(255, 178, 0, 255))
    td.line((6, center, 47, center), fill=(255, 255, 88, 255), width=3)
    return thumb


def output_frame(value):
    image = output_track()
    image.alpha_composite(output_thumb(), (23, round((1-value)*OUTPUT_TRAVEL)))
    return image


def auto_image(on):
    image = Image.new('RGBA', AUTO_BOUNDS[2:])
    draw = ImageDraw.Draw(image)
    draw.rounded_rectangle((1, 1, 83, 42), 21, fill=(15, 10, 19, 255), outline=(108, 62, 120, 255), width=2)
    x = 63 if on else 22
    if on:
        glow = Image.new('RGBA', image.size)
        ImageDraw.Draw(glow).ellipse((x-19, 3, x+19, 41), fill=(255, 203, 0, 180))
        image.alpha_composite(glow.filter(ImageFilter.GaussianBlur(4)))
        draw = ImageDraw.Draw(image)
    draw.ellipse((x-18, 4, x+18, 40), fill=(255, 225, 0, 255) if on else (67, 55, 76, 255),
                 outline=(255, 243, 117, 255) if on else (130, 106, 141, 255), width=1)
    return image


def mix_slider_frame(value):
    image = Image.new('RGBA', MIX_SLIDER_SIZE)
    draw = ImageDraw.Draw(image)
    center = 12+round((MIX_SLIDER_SIZE[0]-24)*value)
    draw.rounded_rectangle((12, 18, 360, 26), 4, fill=(47, 24, 61, 255), outline=(132, 77, 152, 255), width=1)
    if center > 12:
        draw.rounded_rectangle((12, 20, center, 24), 2, fill=YELLOW)
    thumb = Image.new('RGBA', (24, 34))
    td = ImageDraw.Draw(thumb)
    td.rounded_rectangle((1, 1, 22, 32), 6, fill=(85, 64, 99, 255), outline=(189, 158, 204, 255), width=2)
    for y in range(3, 30):
        shade = round(np.interp(y, [3, 9, 18, 29], [196, 139, 60, 103]))
        td.line((4, y, 19, y), fill=(shade, max(0, shade-8), min(255, shade+12), 255))
    td.line((12, 6, 12, 27), fill=YELLOW, width=3)
    image.alpha_composite(thumb, (center-12, 5))
    return image


def meter_leds(clipped=False):
    """Extract exact LED colours/onset states from the original Fatstack scale.

    RangedEnabling and the former filmstrip both quantise to 65 states. The
    clipping overlay includes the always-red 0 dB cell while its flag is set.
    """
    frames = [meter_frame(i/(METER_STATES-1), clipped) for i in range(METER_STATES)]
    for step in range(METER_BARS):
        y = (METER_BARS-1-step)*METER_BAR_STEP+1
        colour = frames[-1].getpixel((1, y))
        if clipped and colour != RED:
            continue  # normal LEDs remain visible beneath the red overlay
        first = next(i for i, frame in enumerate(frames)
                     if frame.getpixel((1, y)) == colour)
        yield step, y, colour, first


def popup_panel(mix=False):
    """Illustrate the native flat panel and fixed captions for source previews."""
    image = Image.new('RGBA', MIX_POPUP_SIZE if mix else POPUP_SIZE, (158, 88, 181, 255))
    draw = ImageDraw.Draw(image)
    draw.rectangle((2, 2, image.width-3, image.height-3), fill=(19, 11, 27, 255))
    if mix:
        draw.text((24, 24), 'DRY / WET MIX', font=font(19), anchor='lm', fill='white')
        draw.text((24, 172), '0% DRY', font=font(17), anchor='lm', fill=(218, 190, 228, 255))
        draw.text((396, 172), 'WET 100%', font=font(17), anchor='rm', fill=(218, 190, 228, 255))
    else:
        draw.text((15, 26), 'OVERSAMPLING', font=font(17), anchor='lm', fill='white')
    return image


def popup_choice(choice, on=False):
    image = Image.new('RGBA', MENU_ROW_SIZE, YELLOW if on else (101, 57, 121, 255))
    draw = ImageDraw.Draw(image)
    inset = 2 if on else 1
    draw.rectangle((inset, inset, 183-inset, 43-inset),
                   fill=(69, 27, 84, 255) if on else (29, 17, 39, 255))
    draw.text((45, 22), choice, font=font(24), anchor='lm', fill=YELLOW if on else 'white')
    if on:
        draw.text((14, 22), '*', font=font(24), anchor='lm', fill=YELLOW)
    return image


def menu_assets():
    Image.new('RGBA', (1, 1)).save(SKINS/'touch-transparent.png')
    track = Image.new('RGBA', MIX_SLIDER_SIZE)
    ImageDraw.Draw(track).rounded_rectangle((12, 18, 360, 26), 4,
        fill=(47, 24, 61, 255), outline=(132, 77, 152, 255), width=1)
    track.save(SKINS/'mix-track.png')
    reveal = Image.new('RGBA', MIX_SLIDER_SIZE)
    ImageDraw.Draw(reveal).rounded_rectangle((12, 20, 360, 24), 2, fill=YELLOW)
    reveal.save(SKINS/'mix-reveal.png')
    mix_slider_frame(1).crop((348, 5, 372, 39)).save(SKINS/'mix-thumb.png')


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--sdk', type=Path, required=True)
    args = parser.parse_args()
    sys.path.insert(0, str(args.sdk/'tools'))
    import gen_ui as ui
    obj = ui.obj
    SKINS.mkdir(parents=True, exist_ok=True)
    background = Image.open(ARTWORK/'clean-plate.png').convert('RGBA')
    # Static asset slicing preserves the supplied branding exactly.
    original = Image.open(ARTWORK/'user-reference.png').convert('RGBA')
    background.paste(original.crop((0, 0, original.width, 270)), (0, 0))
    background = background.resize(CANVAS, Image.Resampling.LANCZOS)
    # Slice the existing caption tiles with their original artwork and type.
    # Parameter IDs stay fixed; only the visible control order changes.
    caption_source_x = {1: 206, 2: 470, 3: 729}
    captions = {parameter: background.crop((x+30, 404, x+214, 441))
                for parameter, x in caption_source_x.items()}
    for x, _, parameter, _ in MAIN_KNOBS:
        background.paste(captions[parameter], (x+30, 404))
    background.save(SKINS/BACKGROUND)
    knob_background().save(SKINS/'knob-body.png')
    knob_pointer().save(SKINS/'knob-pointer.png')
    output_track().save(SKINS/'output-track.png')
    cap = Image.new('RGBA', (OUTPUT_BOUNDS[2], OUTPUT_THUMB_HEIGHT))
    cap.alpha_composite(output_thumb(), (23, 0))
    cap.save(SKINS/'output-thumb.png')
    meter_scale().save(SKINS/'meter-scale.png')
    for on in (False, True):
        auto_image(on).save(SKINS/('auto-on.png' if on else 'auto-off.png'))
    arrow = Image.new('RGBA', (28, 24))
    ImageDraw.Draw(arrow).polygon(((4, 7), (24, 7), (14, 19)), fill=YELLOW)
    arrow.save(SKINS/'down-arrow.png')
    menu_assets()
    # Remove obsolete live assets from the previous, unrelated layout.
    for name in ('os-panel.png', 'selector-bg.png', 'os-on.png', 'os-off.png', 'main-bi.png', 'main-uni.png', 'output-live.png',
                 'mix-popup-slider.png', 'mix-live.png', 'popup-dim.png', 'control-bed.png', 'approved-content.png', 'output-header.png',
                 'meter-live.png', 'meter-clip.png', 'popup-panel.png', 'mix-popup-panel.png',
                 'popup-field.png', 'mix-popup-field.png', 'popup-selected-close.png',
                 'value-box.png', 'output-value.png', 'mix-value.png'):
        (SKINS/name).unlink(missing_ok=True)
    for choice in ('1x', '2x', '4x', '8x'):
        for state in ('on', 'off'):
            (SKINS/f'os-{choice}-{state}.png').unlink(missing_ok=True)
            (SKINS/f'popup-{choice}-{state}.png').unlink(missing_ok=True)
    definitions = []
    def define(name, value):
        definitions.append(obj(('key', name), ('value', value)))
    def entry(name, kind, data, bounds, parameter=None, focus='No'):
        mapping = [] if parameter is None else [('Data', f'Parameter {parameter}')]
        return ui.entry(name, kind, data, ' '.join(map(str, bounds)), focus, 'Show', 'Always', mapping)
    def image_entry(name, path, bounds):
        return entry(name, 'Image', obj(('version', 2), ('imageType', 'Regular'), ('colour', '0'), ('image', path)), bounds)
    def fill_entry(name, colour, bounds):
        return entry(name, 'Image', obj(('version', 2), ('imageType', 'Regular'),
                     ('colour', colour), ('image', '')), bounds)
    def text_entry(name, text, bounds, height, colour='ffffffff', justification='left verticallyCentred'):
        return entry(name, 'Label', obj(('version', 1), ('textStyle', obj(('version', 1),
            ('font', obj(('version', 1), ('name', 'Roboto'), ('style', 'Bold'), ('height', float(height)))),
            ('colour', colour), ('justification', justification), ('case', 'Original'))),
            ('type', 'Text'), ('handleName', 'Data'), ('text', text)), bounds)
    def slider_data(direction, thumb, reveal=''):
        return obj(('version', 4), ('sliderType', 'TrackAndThumb'),
                   ('direction', direction), ('thumbImage', thumb),
                   ('thumbTrackVisible', False), ('revealedImage', reveal),
                   ('revealType', 'Normal'), ('handleName', 'Data'))
    def custom(name, kind, bounds, parameter, focus='No'):
        return entry(name, kind, obj(('version', 1), ('handleName', 'Data')), bounds, parameter, focus)
    def value_label(bounds, height):
        return entry('value', 'Label', obj(('version', 1), ('textStyle', obj(('version', 1),
            ('font', obj(('version', 1), ('name', 'Roboto'), ('style', 'Bold'), ('height', float(height)))),
            ('colour', 'ffffed00'), ('justification', 'horizontallyCentred verticallyCentred'), ('case', 'Original'))),
            ('type', 'Value'), ('handleName', 'Data')), bounds)
    for name, bipolar in (('knob overlay', False), ('knob overlay bipolar', True)):
        define(name, ui.overlay_component('KnobOverlay', ui.knob_overlay_data(bipolar), 'ff100b15'))
    define('value box', ui.component_definition([], [value_label((0, 0, 157, 43), 30)], '00000000'))
    # A non-interactive wrapper keeps the decorative arc from swallowing knob gestures.
    define('knob ring', ui.component_definition([], [
        entry('native arc', 'HaloDisplay', obj(('version', 1), ('lineWidth', 12.0),
              ('lineColour', 'ffffed00'), ('clipColour', 'ffffed00'),
              ('style', 'Circular'), ('handleName', 'Data'),
              ('arcMin', -0.375), ('arcMax', 0.375)), (0, 0, 224, 224))],
        '00000000', ignore_mouse=True))
    children = []
    for x, name, parameter, bipolar in MAIN_KNOBS:
        members = [entry('live knob', 'Knob', obj(('version', 4), ('knobType', 'RotatingImage'),
                          ('foregroundImage', 'knob-pointer.png'), ('backgroundImage', 'knob-body.png'),
                          ('imageScale', 1.0), ('dragOrientation', 'Vertical'), ('handleName', 'Data')),
                         (0, 0, KNOB_SIZE, KNOB_SIZE)),
                   custom('ring', 'knob ring', (10, 10, 224, 224), None),
                   custom('value', 'value box', (44, 263, 157, 43), None)]
        define('main '+name, ui.component_definition(ui.control_actions('knob overlay bipolar' if bipolar else 'knob overlay'), members, '00000000'))
        children.append(custom(name, 'main '+name, (x, MAIN_Y, KNOB_SIZE, 310), parameter, 'Yes'))
    # Read-only shared native meter definitions, instantiated independently per channel.
    for clipped in (False, True):
        leds = []
        if not clipped:
            for step in range(METER_BARS):
                y = (METER_BARS-1-step)*METER_BAR_STEP+1
                leds.append(fill_entry(f'dark LED {step}', 'ff191b16', (1, y, 22, 5)))
        for step, y, colour, first in meter_leds(clipped):
            data = obj(('version', 2), ('imageType', 'Regular'),
                       ('colour', ''.join(f'{c:02x}' for c in (colour[3], *colour[:3]))), ('image', ''))
            leds.append(ui.entry(f'lit LED {step}', 'Image', data, f'1 {y} 22 5',
                        'No', 'Hide', 'Always', invalidating=[f'RangedEnabling/{first}/64/65/Data']))
        define('meter clips' if clipped else 'meter LEDs', ui.component_definition(
            [], leds, '00000000' if clipped else 'ff080908', ignore_mouse=True))
    for x, parameter in METERS:
        children.append(custom(f'live meter {parameter}', 'meter LEDs', (x, METER_Y, *METER_SIZE), parameter))
        children.append(ui.entry(f'clip meter {parameter}', 'meter clips', obj(('version', 1), ('handleName', 'Data')),
            f'{x} {METER_Y} 24 226', 'No', 'Hide', 'Always', [('Data', f'Parameter {parameter}')],
            invalidating=[f'IndexedEnabling/1/2/Parameter {parameter+4}']))
    for x in (31, 999):
        children.append(image_entry(f'meter scale {x}', 'meter-scale.png', (x, METER_Y-3, 43, 240)))
    # Labels precede the transparent Button so no label swallows a tap.
    os_members = [value_label((0, 0, 135, 59), 32), image_entry('arrow', 'down-arrow.png', (132, 18, 28, 24)),
                  entry('open popup', 'Button', ui.button_data('touch-transparent.png', 'touch-transparent.png', 1, 2),
                        (0, 0, *OS_BOUNDS[2:]), 15)]
    os_actions = [ui.action('Enter Pressed', 'Toggle Switch', 'Parameter 15', '')]
    define('oversampling menu', ui.component_definition(os_actions, os_members, '00000000'))
    children.append(custom('Oversampling', 'oversampling menu', OS_BOUNDS, 4, 'Yes'))
    # Direct native Button consumes taps; no label or transparent control overlays it.
    children.append(entry('Auto Gain', 'Button', ui.button_data('auto-on.png', 'auto-off.png', 1, 1), AUTO_BOUNDS, 5, 'Yes'))
    define('mix control', ui.component_definition([
        ui.action('Enter Pressed', 'Toggle Switch', 'Parameter 16', '')], [
        value_label((0, 0, *MIX_BOUNDS[2:]), 31),
        entry('open Mix popup', 'Button', ui.button_data('touch-transparent.png', 'touch-transparent.png', 1, 2),
              (0, 0, *MIX_BOUNDS[2:]), 16)], '00000000'))
    children.append(custom('Mix', 'mix control', MIX_BOUNDS, 6, 'Yes'))
    # Native thumb travel is control height minus cap height: 230 - 38 = 192.
    define('output fader', ui.component_definition([
        ui.action('Mouse Down', 'Q-Link', 'Data', '')], [
        image_entry('Output track', 'output-track.png', (0, 0, *OUTPUT_BOUNDS[2:])),
        entry('Output slider', 'Slider', slider_data('Vertical', 'output-thumb.png'),
              (0, 0, *OUTPUT_BOUNDS[2:]))], '00000000'))
    children.append(custom('Output', 'output fader', OUTPUT_BOUNDS, 0, 'Yes'))
    define('output value', ui.component_definition([], [value_label((0, 0, 100, 32), 22)], '00000000'))
    children.append(custom('Output value', 'output value', (1133, 451, 100, 32), 0))
    # Native fills and fixed Text labels avoid firmware's empty external-menu captions.
    for mix in (False, True):
        width, height = MIX_POPUP_SIZE if mix else POPUP_SIZE
        members = [fill_entry('panel edge', 'ff9e58b5', (0, 0, width, height)),
                   fill_entry('panel fill', 'ff130b1b', (2, 2, width-4, height-4))]
        if mix:
            members += [text_entry('heading', 'DRY / WET MIX', (24, 8, 372, 32), 19),
                        text_entry('dry caption', '0% DRY', (24, 156, 160, 32), 17, 'ffdabee4'),
                        text_entry('wet caption', 'WET 100%', (236, 156, 160, 32), 17,
                                   'ffdabee4', 'right verticallyCentred')]
        else:
            members.append(text_entry('heading', 'OVERSAMPLING', (15, 10, 174, 32), 17))
        define('mix panel' if mix else 'os panel', ui.component_definition([], members, '00000000', ignore_mouse=True))
    for index, choice in enumerate(('1x', '2x', '4x', '8x')):
        selected = [fill_entry('selected edge', 'ffffed00', (0, 0, 184, 44)),
                    fill_entry('selected fill', 'ff451b54', (2, 2, 180, 40)),
                    text_entry('selected caption', choice, (45, 0, 125, 44), 24, 'ffffed00'),
                    text_entry('selected marker', '*', (14, 0, 24, 44), 24, 'ffffed00')]
        define('selected '+choice, ui.component_definition([], selected, '00000000', ignore_mouse=True))
        members = [fill_entry('row edge', 'ff653979', (0, 0, 184, 44)),
                   fill_entry('row fill', 'ff1d1127', (1, 1, 182, 42)),
                   text_entry('caption', choice, (45, 0, 125, 44), 24),
                   ui.entry('selected', 'selected '+choice, obj(('version', 1), ('handleName', 'Data')),
                       '0 0 184 44', 'No', 'Hide', 'Always',
                       invalidating=[f'IndexedEnabling/{index}/4/Data']),
                   entry('select choice', 'Button', ui.button_data('touch-transparent.png', 'touch-transparent.png', index, 4),
                         (0, 0, 184, 44))]
        define('os choice '+choice, ui.component_definition([], members, '00000000'))
    # A drawn, conditional modal is the hardware-proven alternative to the
    # empty native MenuOverlay. Only the appended UI-state parameter opens it.
    popup_members = [entry('dismiss outside', 'Button', ui.button_data('touch-transparent.png', 'touch-transparent.png', 0, 2),
                           (0, 0, *CANVAS), 15),
                     custom('popup panel', 'os panel', (POPUP_X, POPUP_Y, *POPUP_SIZE), None)]
    for index, choice in enumerate(('1x', '2x', '4x', '8x')):
        popup_members.append(custom('choose '+choice, 'os choice '+choice,
            (POPUP_X+10, POPUP_Y+52+index*49, *MENU_ROW_SIZE), None))
    # Native radio Buttons emit nothing when the selected row is tapped again.
    # Only that row gets a transparent close target; other rows still select
    # the actual Oversampling parameter before the worker dismisses the menu.
    for index, choice in enumerate(('1x', '2x', '4x', '8x')):
        popup_members.append(ui.entry('close selected '+choice, 'Button',
            ui.button_data('touch-transparent.png', 'touch-transparent.png', 0, 2),
            f'{POPUP_X+10} {POPUP_Y+52+index*49} {MENU_ROW_SIZE[0]} {MENU_ROW_SIZE[1]}',
            'No', 'Hide', 'Always', [('Data', 'Parameter 15')],
            invalidating=[f'IndexedEnabling/{index}/4/Parameter 4']))
    define('oversampling popup', ui.component_definition([], popup_members, '9b000000'))
    children.append(ui.entry('Oversampling popup', 'oversampling popup', obj(('version', 1), ('handleName', 'Data')),
                             '0 0 1280 628', 'No', 'Hide', 'Always', [('Data', 'Parameter 4')],
                             invalidating=['IndexedEnabling/1/2/Parameter 15']))
    mix_popup_members = [entry('dismiss Mix outside', 'Button', ui.button_data('touch-transparent.png', 'touch-transparent.png', 0, 2),
                              (0, 0, *CANVAS), 16),
                         custom('Mix popup panel', 'mix panel', (MIX_POPUP_X, MIX_POPUP_Y, *MIX_POPUP_SIZE), None),
                         value_label((MIX_POPUP_X+20, MIX_POPUP_Y+47, 380, 44), 34),
                         image_entry('Mix track', 'mix-track.png',
                                     (MIX_POPUP_X+24, MIX_POPUP_Y+100, *MIX_SLIDER_SIZE)),
                         entry('Mix slider', 'Slider', slider_data('Horizontal', 'mix-thumb.png', 'mix-reveal.png'),
                               (MIX_POPUP_X+24, MIX_POPUP_Y+100, *MIX_SLIDER_SIZE))]
    define('mix popup', ui.component_definition([], mix_popup_members, '9b000000'))
    children.append(ui.entry('Mix popup', 'mix popup', obj(('version', 1), ('handleName', 'Data')),
                             '0 0 1280 628', 'No', 'Hide', 'Always', [('Data', 'Parameter 6')],
                             invalidating=['IndexedEnabling/1/2/Parameter 16']))
    root = ui.component_definition([], children, 'ff100b15', bg_image=BACKGROUND)
    replacement = [obj(('key', 'Parameter 4'), ('value', ['1x', '2x', '4x', '8x'])),
                   obj(('key', 'Parameter 5'), ('value', ['Off', 'On'])),
                   obj(('key', 'Parameter 15'), ('value', ['Closed', 'Open'])),
                   obj(('key', 'Parameter 16'), ('value', ['Closed', 'Open']))]
    replacement += [obj(('key', f'Parameter {i}'), ('value', ['Off', 'On'])) for i in range(11, 15)]
    page = obj(('version', 1), ('componentDefinitions', obj(('version', 2), ('importFiles', []), ('localComponentDefinitions', definitions))),
               ('replacementStrings', replacement), ('info', obj(('version', 1), ('type', 'CompleteDescription'))),
               ('tabs', [obj(('version', 1), ('tabName', 'Fatstack'), ('fnKeyIndex', 0), ('fnKeySubIndex', 0),
                             ('componentDefinition', root), ('qlinkBoundsData', []))]))
    (SKINS/'TUI.json').write_text(ui.dump_json(obj(('pageData', page)))+'\n')
    mapping = {str(q): -1 for q in range(1, 17)}
    mapping.update({'13': 3, '14': 1, '15': 2, '16': 0, '9': 4, '10': 5, '11': 6})
    qlinks = {f'Q-Link {q}': mapping[str(q)] for q in range(1, 17)}
    q = {'version': 4, 'info': {'version': 1, 'type': 'CompleteDescription'},
         'Screen Mode Q-Links': {'version': 4, 'map': [{'Tab': 1, 'SubTab': 1, 'Bank Direction': 'RowTopDown', 'Q-Links': qlinks}]},
         'Program Mode Q-Links': {f'Q-Link {i+1}': p for i, p in enumerate([0, 1, 2, 3, 4, 5, 6]+[-1]*9)}}
    (SKINS/'Q-Links.json').write_text(json.dumps(q, indent=2)+'\n')
    # Build-time preview uses these same assets and positions, at reference settings.
    preview = background.copy()
    preview_values = {1: (.8, '80%'), 2: (.65, '65%'), 3: (31/72, '-5.0 dB')}
    for x, name, parameter, bipolar in MAIN_KNOBS:
        value, text = preview_values[parameter]
        preview.alpha_composite(knob_frame(value, bipolar), (x, MAIN_Y))
        ImageDraw.Draw(preview).text((x+122, 470), text, font=font(30), anchor='mm', fill=YELLOW)
    for x, _ in METERS:
        preview.alpha_composite(meter_frame((60-12)/66), (x, METER_Y))
    for x in (31, 999):
        preview.alpha_composite(meter_scale(), (x, METER_Y-3))
    preview.alpha_composite(output_frame(OUTPUT_UNITY), OUTPUT_BOUNDS[:2])
    preview.alpha_composite(auto_image(False), AUTO_BOUNDS[:2])
    preview.alpha_composite(arrow, (OS_BOUNDS[0]+132, OS_BOUNDS[1]+18))
    draw = ImageDraw.Draw(preview)
    draw.text((OS_BOUNDS[0]+67, OS_BOUNDS[1]+29), '1x', font=font(32), anchor='mm', fill=YELLOW)
    draw.text((MIX_BOUNDS[0]+80, MIX_BOUNDS[1]+24), '100%', font=font(31), anchor='mm', fill=YELLOW)
    draw.text((1183, 467), '0.0 dB', font=font(22), anchor='mm', fill=YELLOW)
    preview.save(ROOT/'skin-preview.png')
    menu_preview = preview.copy()
    menu_preview.alpha_composite(Image.new('RGBA', CANVAS, (0, 0, 0, 155)))
    menu_preview.alpha_composite(popup_panel(), (POPUP_X, POPUP_Y))
    for index, choice in enumerate(('1x', '2x', '4x', '8x')):
        menu_preview.alpha_composite(popup_choice(choice, index==0),
                                     (POPUP_X+10, POPUP_Y+52+index*49))
    menu_preview.save(ROOT/'oversampling-popup-preview.png')
    mix_preview = preview.copy()
    mix_preview.alpha_composite(Image.new('RGBA', CANVAS, (0, 0, 0, 155)))
    mix_preview.alpha_composite(popup_panel(True), (MIX_POPUP_X, MIX_POPUP_Y))
    mix_preview.alpha_composite(mix_slider_frame(.65), (MIX_POPUP_X+24, MIX_POPUP_Y+100))
    ImageDraw.Draw(mix_preview).text((MIX_POPUP_X+210, MIX_POPUP_Y+69), '65%', font=font(34), anchor='mm', fill=YELLOW)
    # Use the same example value in the main pill as the open slider.
    main_pill = background.crop((MIX_BOUNDS[0], MIX_BOUNDS[1], MIX_BOUNDS[0]+MIX_BOUNDS[2], MIX_BOUNDS[1]+MIX_BOUNDS[3]))
    ImageDraw.Draw(main_pill).text((80,24), '65%', font=font(31), anchor='mm', fill=YELLOW)
    dim_pill = Image.new('RGBA', main_pill.size, (0,0,0,155)); main_pill.alpha_composite(dim_pill)
    mix_preview.alpha_composite(main_pill, MIX_BOUNDS[:2])
    mix_preview.save(ROOT/'mix-popup-preview.png')
    for x, level in ((90, 1.5), (1093, 6)):
        preview.alpha_composite(meter_frame((60+level)/66, True), (x, METER_Y))
    preview.save(ROOT/'clipping-preview.png')
    print('Generated FreqHeads reference skin: live knobs/rings, +6 dB meters, +12 dB Output, menu, toggle and Mix')


if __name__ == '__main__':
    main()
