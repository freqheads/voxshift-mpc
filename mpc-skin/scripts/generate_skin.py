#!/usr/bin/env python3
"""Build the concept-derived MPC skin, preserving the firmware's duplicate keys."""
import json
from pathlib import Path
import sys

from concept_art import build

root = Path(__file__).resolve().parents[2]
project = root/'plugins/VoxShift'
sys.path.insert(0, str(root/'mpc-skin/scripts'))
import gen_ui as ui


def rect(box):
    return ' '.join(str(v) for v in box)


def bound(name, kind, data, box, parameter, focus='Yes', invalidating=None):
    return ui.entry(name, kind, data, rect(box), focus, 'Hide', 'Always',
                    remap=[('Data', f'Parameter {parameter}')], invalidating=invalidating)


def button(name, on_image, off_image, button_id, group_size, box, parameter,
           focus='Yes', invalidating=None):
    """Resolve a built-in button directly to its absolute native parameter.

    The empty entry remap avoids relying on inherited Data scope for button
    input. This compatibility trial does not establish the firmware failure's
    cause; bounds, gestures, images and conditional visibility stay unchanged.
    """
    data = ui.Obj((key, f'Parameter {parameter}' if key == 'handleName' else value)
                  for key, value in ui.button_data(on_image, off_image, button_id, group_size))
    return ui.entry(name, 'Button', data, rect(box), focus, 'Hide', 'Always',
                    invalidating=invalidating)


def component(name, children, actions=()):
    return ui.obj(('key', name), ('value', ui.component_definition(list(actions), children, '0')))


def style(height, colour='ffbff3ff'):
    return ui.obj(('version', 1), ('font', ui.obj(('version', 1), ('name', 'Roboto'),
        ('style', 'Regular'), ('height', float(height)))), ('colour', colour),
        ('justification', 'horizontallyCentred verticallyCentred'), ('case', 'Original'))


def image_part(name, image, box, *, handle='Data', first=None, last=None, frames=None, extra_gates=()):
    """Place model-free artwork; explicit native gates select its state.

    Regular images have no own data handle. Stock MPC skins use Show for
    invalid own data and apply separate invalidating handles for conditions.
    """
    invalidating = list(extra_gates)
    if first is not None:
        invalidating.insert(0, f'RangedEnabling/{first}/{last}/{frames}/{handle}')
    return ui.entry(name, 'Image', ui.obj(('version', 2), ('imageType', 'Regular'),
        ('colour', '0'), ('image', image)), rect(box), 'No', 'Show', 'Always',
        invalidating=invalidating or None)


def relative(box, parent):
    return [box[0]-parent[0], box[1]-parent[1], box[2], box[3]]


def main():
    layout = build()
    skin = project/'skins'
    children, definitions, hit_targets, meter_tracks = [], [], [], []
    for name, parameter in [('pitch', 1), ('formant', 2), ('drive', 5), ('mix', 6)]:
        box = layout['knobs'][name]
        definition = 'concept-'+name
        widgets = []
        layer = layout['layers'][name]
        for index, patch in enumerate(layer['patches']):
            widgets.append(image_part(f'{name} arc {index}', patch['image'], relative(patch['bounds'], box),
                handle=f'Parameter {parameter}', first=patch['first'], last=patch['last'], frames=layer['frames']))
        pointer = layout['pointers'][name]
        widgets.append(ui.entry(name+' pointer', 'Knob', ui.obj(('version', 4),
            ('knobType', 'RotatingImage'), ('foregroundImage', pointer['image']),
            ('backgroundImage', 'hit.png'), ('imageScale', 1.0),
            ('dragOrientation', 'Vertical'), ('handleName', 'Data')),
            rect(relative(pointer['bounds'], box)), 'No', 'Hide', 'Always'))
        # Keep the entire original knob face interactive while native rotation
        # reuses a single pointer bitmap. No film strip or invisible full-size
        # texture is needed for this drag surface.
        text = style(1, '00000000')
        widgets.append(ui.entry(name+' drag', 'Knob', ui.obj(('version', 4),
            ('knobType', 'ValueSlider'), ('textStyle', text), ('dragOrientation', 'Vertical'),
            ('handleName', 'Data')), f'0 0 {box[2]} {box[3]}', 'No', 'Hide', 'Always'))
        definitions.append(component(definition, widgets, ui.control_actions('number overlay')))
        children.append(bound(name, definition, ui.obj(('version', 1), ('handleName', 'Data')), box, parameter))

    for name, parameter in [('Pitch', 1), ('Formant', 2), ('Drive', 5), ('Mix', 6), ('Output', 0), ('Preset', 10)]:
        box = layout['readouts'][name]
        data = ui.obj(('version', 4), ('knobType', 'ValueSlider'), ('textStyle', style(34 if name != 'Preset' else 35)),
                      ('dragOrientation', 'Vertical'), ('handleName', 'Data'))
        definition = 'readout-'+name
        widget = ui.entry(name+' value', 'Knob', data, f'0 0 {box[2]} {box[3]}', 'No', 'Hide', 'Always')
        overlay = 'preset menu' if name == 'Preset' else 'number overlay'
        actions = ui.control_actions(overlay)
        if name == 'Preset':
            # Opening a choice menu is a single press, unlike a numeric editor.
            actions = [ui.action('Mouse Down', 'Show Overlay', 'Data', overlay),
                       ui.action('Enter Pressed', 'Show Overlay', 'Data', overlay)]
        definitions.append(component(definition, [widget], actions))
        children.append(bound(name+' readout', definition, ui.obj(('version', 1), ('handleName', 'Data')), box, parameter))

    # Boolean controls let native Button state paint their existing ON crops
    # directly. Final full-face targets remain present in both states and use
    # the SDK's one-button toggle mode, without indexed visibility gates.
    for name, parameter in [('link', 3), ('bypass', 7)]:
        light = layout['button_lights'][name]
        children.append(button(name+' indicator', light['image'], 'hit.png', 1, 1,
                               light['bounds'], parameter, focus='No'))
        touch = layout['touch_images'][name]
        hit_targets.append(button(name+' hit target', touch, touch, 1, 1,
                                  layout['buttons'][name], parameter, focus='No'))
    for step, name in enumerate(('transpose', 'quantize', 'robot')):
        light = layout['button_lights'][name]
        children.append(image_part(name+' light', light['image'], light['bounds'],
            extra_gates=[f'IndexedEnabling/{step}/3/Parameter 4']))
        children.append(button(name, 'hit.png', 'hit.png', step, 3, layout['buttons'][name], 4))
        # Keep the whole artwork clickable, including its painted caption.
        # Touch targets do not consume a first press just to take HW focus.
        touch = layout['touch_images'][name]
        hit_targets.append(button(name+' hit target', touch, touch, step, 3,
                                  layout['buttons'][name], 4, focus='No'))

    children.append(bound('Output fader', 'Slider', ui.obj(('version', 4),
                          ('sliderType', 'TrackAndThumb'), ('direction', 'Vertical'),
                          ('thumbImage', layout['fader_thumb']['image']), ('thumbTrackVisible', False),
                          ('revealedImage', 'hit.png'), ('revealType', 'Normal'), ('handleName', 'Data')),
                          layout['fader'], 0))
    # An empty final child consumes meter touches without painting anything.
    # Native sliders provide the firmware's working value-driven repaint
    # path, but must not expose editing of their telemetry parameters.
    definitions.append(ui.obj(('key', 'meter touch shield'), ('value',
        ui.component_definition([], [], '00000000', ignore_mouse=False))))
    for name, parameter, clip_parameter in [('meter-left', 8, 11), ('meter-right', 9, 12)]:
        box = layout['meter_footprints'][name]
        widgets = []
        # Reveal the original full-level artwork directly from the native
        # parameter value. Visibility gates and native Indicator selection
        # stayed frozen on hardware despite changing numeric values. The
        # native Slider reveal was confirmed moving in the proper location.
        # This intentionally allows a partially lit cell at the fill boundary.
        def reveal(part, material, source_parameter):
            local = relative(material['bounds'], box)
            if not (0 <= local[0] and 0 <= local[1] and
                    local[0]+local[2] <= box[2] and local[1]+local[3] <= box[3]):
                raise ValueError(name+' '+part+' lies outside its meter track')
            data = ui.obj(('version', 4), ('sliderType', 'TrackAndThumb'),
                ('direction', 'Vertical'), ('thumbImage', 'hit.png'), ('thumbTrackVisible', False),
                ('revealedImage', material['image']), ('revealType', 'Normal'),
                ('handleName', f'Parameter {source_parameter}'))
            widgets.append(ui.entry(name+' '+part, 'Slider', data, rect(local), 'No', 'Show', 'Always'))

        reveal('level', layout['meter_reveals'][name], parameter)
        # Native Meter places the held peak continuously inside the original
        # normal-cell faces. Its cadence and interpolation follow the firmware,
        # replacing the previous whole-cell marker positions.
        hold = layout['holds'][name]
        positions = hold['positions']
        first = positions[0]['bounds']
        top = min(position['bounds'][1] for position in positions)
        bottom = max(position['bounds'][1]+position['bounds'][3] for position in positions)
        peak_bounds = [first[0], top, first[2], bottom-top]
        peak = ui.obj(('version', 3), ('direction', 'Up'), ('invert', False),
            ('inactiveImage', ''), ('peakImage', ''), ('rmsImage', ''),
            ('peakHandle', 'Invalid'), ('rmsHandle', 'Invalid'),
            ('peakHoldHandle', f'Hold/Parameter {parameter}'),
            ('peakHoldSize', hold['size'][1]), ('peakHoldColour', hold['colour']))
        widgets.append(ui.entry(name+' peak hold', 'Meter', peak, rect(relative(peak_bounds, box)),
                                'No', 'Show', 'Always'))
        # The native peak marker is independent of the clip flag. Reuse the
        # existing normal image to cover it while clipping, without adding a
        # mask texture or a conditional visibility gate.
        reveal('clip peak cover', layout['meter_reveals'][name], clip_parameter)
        reveal('clip', layout['clips'][name], clip_parameter)
        # Separate boolean telemetry makes the whole red clip crop visible
        # only after an actual clipped output sample. Its lower boundary is
        # the original 0 dBFS tick, independent of the normal fill position.
        widgets.append(ui.entry(name+' touch shield', 'meter touch shield',
            ui.obj(('version', 1), ('handleName', f'Parameter {parameter}')),
            f'0 0 {box[2]} {box[3]}', 'No', 'Show', 'Always'))
        kind = 'concept-'+name
        definitions.append(ui.obj(('key', kind), ('value',
            ui.component_definition([], widgets, '00000000', ignore_mouse=True))))
        # Absolute handles avoid inherited Output-model aliases. The track
        # remains present at silence, with the normal and clip reveals empty.
        meter_tracks.append(ui.entry(name+' track', kind,
            ui.obj(('version', 1), ('handleName', f'Parameter {parameter}')),
            rect(box), 'No', 'Show', 'Always'))

    # A radio button's target is the preceding/following choice; only the pair
    # for the current preset is visible. No unimplemented firmware command is used.
    for selected in range(7):
        for name, delta in [('previous', -1), ('next', 1)]:
            children.append(button(f'{name} from {selected}', 'hit.png', 'hit.png',
                                   (selected+delta)%7, 7, layout['buttons'][name], 10,
                                   invalidating=[f'IndexedEnabling/{selected}/7/Parameter 10']))
            touch = layout['touch_images'][name]
            hit_targets.append(button(f'{name} preset hit {selected}', touch, touch,
                                      (selected+delta)%7, 7, layout['buttons'][name], 10, focus='No',
                                      invalidating=[f'IndexedEnabling/{selected}/7/Parameter 10']))

    # A narrower Bypass-style switch fits directly beside Bypass.
    live = layout['live_button']
    children.append(button('Live switch', live['image'], live['image'], 1, 1,
                           live['bounds'], 13, focus='No'))
    children.append(button('Live indicator', live['indicator_image'],
                           'hit.png', 1, 1, live['indicator_bounds'], 13, focus='No'))
    touch = layout['touch_images']['bypass']
    hit_targets.append(button('Live hit target', touch, touch, 1, 1,
                              live['bounds'], 13, focus='No'))

    # Later components receive presses first in the MPC skin renderer.
    children.extend(hit_targets)

    definitions += [
        ui.obj(('key', 'number overlay'), ('value', ui.overlay_component('KnobOverlay', ui.knob_overlay_data(), 'ff14141a'))),
        ui.obj(('key', 'preset menu'), ('value', ui.overlay_component('MenuOverlay', ui.menu_overlay_data(), 'ff14141a'))),
        component('Concept surface', children),
    ]
    replacements = [(3, ['Off', 'On']), (4, ['Transpose', 'Quantize', 'Robot']), (7, ['Off', 'On']),
                    (13, ['Off', 'On']),
                    (10, ['Neutral', 'Deep House', 'High Double', 'Dark Formant', 'Hard Tune', 'Robot C5', 'Linked Tape'])]
    surface = ui.entry('Concept surface', 'Concept surface', ui.obj(('version', 1), ('handleName', 'Data')),
                       '0 0 1280 628', 'Children', 'Show', 'Always', remap=[('Data', 'Parameter 0')])
    tab = ui.obj(('version', 1), ('tabName', 'VOICE'), ('fnKeyIndex', 0), ('fnKeySubIndex', 0),
        # Keep the two native meter tracks outside the full-panel surface and
        # after it in paint order. Their absolute bounds and art stay intact.
        ('componentDefinition', ui.component_definition([], [surface, *meter_tracks], 'ff15151b', bg_image='concept-panel.png')),
        ('qlinkBoundsData', ['2 2 1276 624']*4))
    tui = ui.obj(('pageData', ui.obj(('version', 1),
        ('componentDefinitions', ui.obj(('version', 2), ('importFiles', []), ('localComponentDefinitions', definitions))),
        ('replacementStrings', [ui.obj(('key', f'Parameter {i}'), ('value', names)) for i, names in replacements]),
        ('info', ui.obj(('version', 1), ('type', 'CompleteDescription'))), ('tabs', [tab]))))
    (skin/'TUI.json').write_text(ui.dump_json(tui)+'\n')
    mapping = {str(i): -1 for i in range(1, 17)}
    mapping.update({'13': 1, '14': 2, '15': 5, '16': 6, '9': 0, '10': 3, '11': 4, '12': 7, '5': 10, '6': 13})
    qmap = {f'Q-Link {i}': mapping[str(i)] for i in range(1, 17)}
    qlinks = {'version': 4, 'info': {'version': 1, 'type': 'CompleteDescription'},
              'Screen Mode Q-Links': {'version': 4, 'map': [{'Tab': 1, 'SubTab': 1, 'Bank Direction': 'RowTopDown', 'Q-Links': qmap}]},
              'Program Mode Q-Links': qmap}
    (skin/'Q-Links.json').write_text(json.dumps(qlinks, indent=2)+'\n')
    print('Bound four concept knobs, six readouts, stereo meters, output fader, Link/Bypass, three modes and preset arrows')


if __name__ == '__main__':
    main()
