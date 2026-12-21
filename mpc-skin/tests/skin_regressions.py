"""Check live FreqHeads controls, uncluttered touch targets and peak-meter geometry."""
import json
import hashlib
from os import environ
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

root = Path(__file__).resolve().parents[1]
skins = root/'plugins/Fatstack/skins'
page = json.loads((skins/'TUI.json').read_text())['pageData']
defs = {d['key']: d['value'] for d in page['componentDefinitions']['localComponentDefinitions']}
root_entries = page['tabs'][0]['componentDefinition']['componentsData']
children = {e['componentData']['name']: e for e in root_entries}


def bounds(entry):
    return tuple(map(int, entry['bounds']['bounds'].split()))


def binding(entry):
    return {m['key']: m['value'] for m in entry['handle remapping']['map']}


def intersects(a, b):
    x,y,w,h = a
    xx,yy,ww,hh = b
    return x < xx+ww and xx < x+w and y < yy+hh and yy < y+h


def check_custom_data(node):
    if isinstance(node, dict):
        component = node.get('componentData', {})
        if component.get('type') in defs:
            assert component.get('data', {}).get('version') == 1
            assert component['data'].get('handleName') == 'Data', 'Custom component missing its required Data handle'
        for value in node.values():
            check_custom_data(value)
    elif isinstance(node, list):
        for value in node:
            check_custom_data(value)


# Check all textures, including filmstrips not directly exercised below.
for texture in skins.glob('*.png'):
    with Image.open(texture) as image:
        assert max(image.size) < 16384, f'{texture.name} exceeds the catalog texture limit'

check_custom_data(page)
try:
    check_custom_data({'componentData': {'type': 'main FATNESS', 'data': {'version': 1}}})
except AssertionError:
    pass
else:
    raise AssertionError('Blank-screen guard accepted a missing custom-component handle')

# Exactly seven live user controls; monitor overlays must never take focus.
controls = {'Output': 0, 'FATNESS': 1, 'COLOR': 2, 'GAIN': 3, 'Oversampling': 4, 'Auto Gain': 5, 'Mix': 6}
assert {n for n,e in children.items() if e['bounds']['acceptsHWFocus']=='Yes'} == set(controls)
for name, parameter in controls.items():
    e = children[name]
    assert binding(e) == {'Data': f'Parameter {parameter}'}
    x,y,w,h = bounds(e)
    assert x>=0 and y>=0 and x+w<=1280 and y+h<=628
    for later in root_entries[root_entries.index(e)+1:]:
        if later['componentData']['name'] in ('Oversampling popup','Mix popup'):
            continue  # separately checked conditional modal; hidden by default
        assert not intersects(bounds(e), bounds(later)), f'A later widget covers {name}'
for name, e in children.items():
    x,y,w,h = bounds(e)
    assert x>=0 and y>=0 and w>0 and h>0 and x+w<=1280 and y+h<=628, name

# Fixed text remains visible independently of broken external-plugin MenuOverlay labels.
os = children['Oversampling']
osdef = defs[os['componentData']['type']]
replacements = {x['key']: x['value'] for x in page['replacementStrings']}
assert replacements['Parameter 4'] == ['1x','2x','4x','8x']
assert replacements['Parameter 15'] == ['Closed','Open']
assert not any(e['componentData']['type'] in ('ComboBox','MenuOverlay') for d in defs.values() for e in d['componentsData'])
opener=osdef['componentsData'][-1]
assert opener['componentData']['type']=='Button' and binding(opener)=={'Data':'Parameter 15'}
assert opener['componentData']['data']['buttonId']==1 and opener['componentData']['data']['numButtonsInGroup']==2
assert bounds(opener)[2:]==bounds(os)[2:] and opener['bounds']['acceptsHWFocus']=='No'
assert any(a['onAction']=='Enter Pressed' and a['handler']=='Toggle Switch' and a['handleName']=='Parameter 15' for a in osdef['actions'])
popup=children['Oversampling popup']
assert root_entries[-2] is popup and root_entries[-1]['componentData']['name']=='Mix popup'
assert popup['bounds']['showWhenDataModelInvalid']=='Hide'
assert popup['bounds']['additionalInvalidatingHandles']==['IndexedEnabling/1/2/Parameter 15']
assert binding(popup)=={'Data':'Parameter 4'} and bounds(popup)==(0,0,1280,628)
items=defs[popup['componentData']['type']]['componentsData']
backdrop=items[0]
assert backdrop['componentData']['type']=='Button' and bounds(backdrop)==(0,0,1280,628)
assert binding(backdrop)=={'Data':'Parameter 15'}
assert backdrop['componentData']['data']['buttonId']==0 and backdrop['componentData']['data']['numButtonsInGroup']==2
rows=[e for e in items if e['componentData']['name'].startswith('choose ')]
assert [e['componentData']['name'] for e in rows]==['choose 1x','choose 2x','choose 4x','choose 8x']
selected=[e for e in items if e['componentData']['name'].startswith('close selected ')]
assert len(items)==10 and len(selected)==4
for index,(row,target) in enumerate(zip(rows,selected)):
    assert not binding(row) and row['bounds']['acceptsHWFocus']=='No'
    members=defs[row['componentData']['type']]['componentsData']
    button=members[-1]
    assert button['componentData']['type']=='Button' and not binding(button)
    assert bounds(button)==(0,0,184,44)
    data=button['componentData']['data']
    assert data['buttonId']==index and data['numButtonsInGroup']==4
    assert data['onImage']==data['offImage']=='touch-transparent.png'
    caption=members[2]['componentData']['data']
    assert caption['type']=='Text' and caption['text']==('1x','2x','4x','8x')[index]
    highlight=members[-2]
    assert highlight['bounds']['showWhenDataModelInvalid']=='Hide'
    assert highlight['bounds']['additionalInvalidatingHandles']==[f'IndexedEnabling/{index}/4/Data']
    hd=defs[highlight['componentData']['type']]
    assert hd['ignoreMousePresses'] is True
    assert hd['componentsData'][2]['componentData']['data']['text']==caption['text']
    # The selected radio row's separate target still closes without changing the choice.
    assert bounds(target)==bounds(row) and binding(target)=={'Data':'Parameter 15'}
    assert target['componentData']['type']=='Button'
    assert target['componentData']['data']['buttonId']==0 and target['componentData']['data']['numButtonsInGroup']==2
    assert target['bounds']['showWhenDataModelInvalid']=='Hide'
    assert target['bounds']['additionalInvalidatingHandles']==[f'IndexedEnabling/{index}/4/Parameter 4']
    for later in items[items.index(row)+1:]:
        if later is target:continue
        assert not intersects(bounds(row),bounds(later)), 'A later widget swallows a choice-row tap'
# Native panel decorations cannot intercept the full-sized popup controls.
for name,captions in [('os panel',{'OVERSAMPLING'}),('mix panel',{'DRY / WET MIX','0% DRY','WET 100%'})]:
    panel=defs[name]
    assert panel['ignoreMousePresses'] is True
    assert {e['componentData']['data']['text'] for e in panel['componentsData']
            if e['componentData']['type']=='Label'}==captions
    assert all(e['bounds']['acceptsHWFocus']=='No' for e in panel['componentsData'])

auto = children['Auto Gain']
assert auto['componentData']['type']=='Button'
button = auto['componentData']['data']
assert button['buttonId']==1 and button['numButtonsInGroup']==1 and button['handleName']=='Data'
for key in ('onImage','offImage'):
    assert Image.open(skins/button[key]).size==bounds(auto)[2:]
assert (skins/button['onImage']).read_bytes() != (skins/button['offImage']).read_bytes()

# Native knobs share a static metal body and continuously rotated pointer.
for name in ('FATNESS','COLOR','GAIN'):
    d = defs[children[name]['componentData']['type']]
    k, ring, label = d['componentsData']
    assert k['componentData']['type']=='Knob'
    data=k['componentData']['data']
    assert data['knobType']=='RotatingImage' and data['version']==4
    assert data['foregroundImage']=='knob-pointer.png' and data['backgroundImage']=='knob-body.png'
    assert data['imageScale']==1 and data['dragOrientation']=='Vertical'
    assert bounds(k)==(0,0,244,244) and bounds(ring)==(10,10,224,224)
    body=Image.open(skins/data['backgroundImage']).convert('RGBA')
    pointer=Image.open(skins/data['foregroundImage']).convert('RGBA')
    assert body.size==pointer.size==(244,244)
    assert body.getpixel((0,0))[3]==0 and pointer.getpixel((0,0))[3]==0
    # The native pointer's neutral image points upward; the engine rotates it +/-135 degrees.
    white=(np.asarray(pointer)[...,:3]>245).all(axis=2)&(np.asarray(pointer)[...,3]>200)
    ys,xs=np.where(white)
    assert len(xs)>15 and abs(xs.mean()-122)<2 and ys.mean()<90
    for angle in (135,-135):
        image=np.asarray(pointer.rotate(angle,Image.Resampling.BICUBIC))
        white=(image[...,:3]>245).all(axis=2)&(image[...,3]>200)
        ys,xs=np.where(white)
        assert len(xs)>10 and ys.mean()>122
        assert xs.mean()<122 if angle>0 else xs.mean()>122
    for side in ('focussed','unfocussed'):
        assert d['backgroundData'][side]['colour'].startswith('00')
    overlay='knob overlay bipolar' if name=='GAIN' else 'knob overlay'
    assert any(a.get('additionalData')==overlay for a in d['actions'])
ring=defs['knob ring']
assert ring['ignoreMousePresses'] is True
arc=ring['componentsData'][0]
assert arc['componentData']['type']=='HaloDisplay' and arc['bounds']['acceptsHWFocus']=='No'
arc=arc['componentData']['data']
assert arc['style']=='Circular' and arc['arcMin']==-0.375 and arc['arcMax']==0.375
assert arc['lineWidth']==12 and arc['lineColour']==arc['clipColour']=='ffffed00'

# The reference has no extra OUTPUT title or fader number scale. Unnumbered
# guide ticks share the OUT meter rows; the readout still shows actual gain.
assert 'Output header' not in children and not (skins/'output-header.png').exists()
output = children['Output']
assert output['componentData']['type']=='output fader'
od = defs['output fader']['componentsData']
assert len(od)==2 and bounds(od[0])==bounds(od[1])==(0,0,148,230)
assert od[1]['componentData']['type']=='Slider'
data = od[1]['componentData']['data']
assert data['sliderType']=='TrackAndThumb' and data['direction']=='Vertical'
assert data['thumbTrackVisible'] is False and data['revealedImage']==''
ox,oy,ow,oh = bounds(output)
track=Image.open(skins/'output-track.png').convert('RGBA')
thumb=Image.open(skins/data['thumbImage']).convert('RGBA')
assert track.size==(ow,oh)==(148,230) and thumb.size==(148,38)
# Native slider travel matches the original 192-pixel rail; preserve the full touch target.
frames=[]
for index in range(65):
    frame=track.copy()
    frame.alpha_composite(thumb,(0,round((1-index/64)*(oh-thumb.height))))
    frames.append(np.asarray(frame))
frames=np.array(frames)
assert frames[...,3].min()==0, 'Output backing hides the artwork'
positions=[]
for frame in (0,64):
    ys,xs = np.where((frames[frame,:,:72,:3]==(255,255,88)).all(axis=2))
    assert len(xs)>20 and xs.min()>0 and xs.max()<ow-1
    assert ys.min()>0 and ys.max()<oh-1
    positions.append(ys.mean())
assert positions[0]>positions[1]
scale = frames[0]
assert not scale[:,95:,3].any(), 'Numbered fader captions returned'
rows = np.flatnonzero((scale[:,85,:3]==(218,190,228)).all(axis=1)&(scale[:,85,3]>0))
groups = np.split(rows,np.where(np.diff(rows)>1)[0]+1)
centres = np.array([g.min() for g in groups if len(g)])
assert len(centres)==8 and np.all(np.diff(centres)==27), 'Fader guide marks are not equally spaced'
assert np.array_equal(centres+oy,np.arange(248,438,27)), 'Fader marks do not align with the OUT meter rows'
# Min/max and unity still use the unchanged -24..+12 dB gain mapping.
for db in (-24,-18,-12,-6,0,6,12):
    frame=round((db+24)/36*64)
    ys,xs=np.where((frames[frame,:,:72,:3]==(255,255,88)).all(axis=2))
    assert abs(ys.mean()-(19+(1-(db+24)/36)*192))<=2
assert binding(children['Output value'])==binding(output)

# Reconstruct only Fatstack's native LED rectangles, not a general TUI renderer.
# Frozen decoded-pixel hashes were acquired from the former 65-frame strips.
def led_frames(definition):
    d=defs[definition]
    assert d['ignoreMousePresses'] is True and not d['actions']
    colour=d['backgroundData']['unfocussed']['colour']
    def rgba(text):
        value=int(text,16)
        return ((value>>16)&255,(value>>8)&255,value&255,(value>>24)&255)
    result=[]
    for frame in range(65):
        image=Image.new('RGBA',(24,226),rgba(colour))
        for e in d['componentsData']:
            assert e['componentData']['type']=='Image' and e['bounds']['acceptsHWFocus']=='No'
            data=e['componentData']['data']
            assert data['image']=='' and data['imageType']=='Regular'
            conditions=e['bounds'].get('additionalInvalidatingHandles',[])
            if conditions:
                assert len(conditions)==1 and e['bounds']['showWhenDataModelInvalid']=='Hide'
                kind,first,last,steps,handle=conditions[0].split('/')
                assert kind=='RangedEnabling' and steps=='65' and handle=='Data'
                if not int(first)<=frame<=int(last):continue
            x,y,w,h=bounds(e)
            assert (x,w,h)==(1,22,5) and 0<=y<226
            ImageDraw.Draw(image).rectangle((x,y,x+w-1,y+h-1),fill=rgba(data['colour']))
        result.append(np.asarray(image))
    return np.array(result)
normal=led_frames('meter LEDs')
overlay=led_frames('meter clips')
clipped=normal.copy()
mask=overlay[...,3]>0
clipped[mask]=overlay[mask]
assert hashlib.sha256(normal.tobytes()).hexdigest()=='8019ad6c8906f60fb349e4d9b213f489046870991bbbdfacff473855002030c0'
assert hashlib.sha256(clipped.tobytes()).hexdigest()=='f90d96284f389090784164bb13d83e716b2d9a89fb9f1557a0df813833d98b4b'
changed=np.any(normal!=clipped,axis=3)
assert np.count_nonzero(changed)>100 and np.all(clipped[changed]==(255,35,25,255))
assert np.array_equal(normal[:,34:],clipped[:,34:]), 'Clipping recolors cells below 0 dB'
red_counts=[]
for db in (0,1.5,3,6):
    frame = round((db+60)/66*64)
    red_counts.append(np.count_nonzero((clipped[frame]==(255,35,25,255)).all(axis=2)))
assert red_counts[0]<red_counts[1]<red_counts[2]<red_counts[3], 'Clip height does not distinguish overload magnitude'
assert red_counts[-1]<=5*22*5, 'Too much of the meter turns red'
for parameter in range(7,11):
    live = children[f'live meter {parameter}']
    red = children[f'clip meter {parameter}']
    assert binding(live)==binding(red)=={'Data':f'Parameter {parameter}'}
    assert live['bounds']['acceptsHWFocus']==red['bounds']['acceptsHWFocus']=='No'
    assert bounds(live)==bounds(red) and bounds(live)[2:]==(24,226)
    assert red['bounds']['showWhenDataModelInvalid']=='Hide'
    assert red['bounds']['additionalInvalidatingHandles']==[f'IndexedEnabling/1/2/Parameter {parameter+4}']
    assert root_entries.index(red)>root_entries.index(live)
for name in ('meter scale 31','meter scale 999'):
    assert bounds(children[name])[2:]==Image.open(skins/'meter-scale.png').size==(43,240)

# Tapping MIX opens its own large horizontal slider; no close-X controls.
mix = defs[children['Mix']['componentData']['type']]
assert mix['componentsData'][0]['componentData']['data']['type']=='Value'
trigger=mix['componentsData'][-1]
assert trigger['componentData']['type']=='Button' and binding(trigger)=={'Data':'Parameter 16'}
assert trigger['componentData']['data']['onImage']=='touch-transparent.png'
assert replacements['Parameter 16']==['Closed','Open']
assert any(a['onAction']=='Enter Pressed' and a['handler']=='Toggle Switch' and a['handleName']=='Parameter 16' for a in mix['actions'])
mp=children['Mix popup']
assert binding(mp)=={'Data':'Parameter 6'}
assert mp['bounds']['showWhenDataModelInvalid']=='Hide' and mp['bounds']['additionalInvalidatingHandles']==['IndexedEnabling/1/2/Parameter 16']
mc=defs[mp['componentData']['type']]['componentsData']
assert len(mc)==5 and binding(mc[0])=={'Data':'Parameter 16'}
assert mc[0]['componentData']['type']=='Button' and mc[0]['componentData']['data']['buttonId']==0
slider=mc[-1]
assert slider['componentData']['name']=='Mix slider' and slider['componentData']['type']=='Slider' and not binding(slider)
assert slider['componentData']['data']['direction']=='Horizontal'
assert slider['componentData']['data']['sliderType']=='TrackAndThumb'
assert mc[2]['componentData']['data']['type']=='Value' and not intersects(bounds(mc[2]),bounds(slider)), 'Mix value swallows slider touches'
sw,sh=bounds(slider)[2:]
data=slider['componentData']['data']
assert data['thumbTrackVisible'] is False and data['revealType']=='Normal'
track=Image.open(skins/'mix-track.png').convert('RGBA')
reveal=Image.open(skins/data['revealedImage']).convert('RGBA')
thumb=Image.open(skins/data['thumbImage']).convert('RGBA')
assert track.size==reveal.size==(sw,sh)==(372,44) and thumb.size==(24,34)
frames=65
pixels=[]
for index in range(frames):
    left=round(index/64*(sw-thumb.width))
    frame=track.copy()
    frame.alpha_composite(reveal.crop((0,0,left+thumb.width//2,sh)),(0,0))
    frame.alpha_composite(thumb,(left,(sh-thumb.height)//2))
    pixels.append(np.asarray(frame))
pixels=np.array(pixels)
centres=[]
for frame in range(frames):
    ys,xs=np.where((pixels[frame,:,:,:3]==(255,237,0)).all(axis=2)&(np.indices((sh,sw))[0]>=11)&(np.indices((sh,sw))[0]<=18))
    assert len(xs)>10 and xs.min()>0 and xs.max()<sw-1, 'Mix thumb clips at an endpoint'
    centres.append(xs.mean())
assert np.all(np.diff(centres)>=0) and centres[-1]-centres[0]>345, 'Mix slider fails to span dry to wet'
assert not any('close' in e['componentData']['name'].lower() for e in mc), 'A close-X widget returned to Mix'
for name in ('oversampling popup','mix popup'):
    for side in ('focussed','unfocussed'):
        assert defs[name]['backgroundData'][side]['colour']=='9b000000'
    backdrop=defs[name]['componentsData'][0]['componentData']['data']
    assert backdrop['onImage']==backdrop['offImage']=='touch-transparent.png'
assert Image.open(skins/'touch-transparent.png').size==(1,1)
assert Image.open(skins/'touch-transparent.png').getchannel('A').getextrema()==(0,0)
for obsolete in ('main-bi.png','main-uni.png','output-live.png','mix-popup-slider.png','popup-dim.png','mix-live.png',
                 'meter-live.png','meter-clip.png','popup-panel.png','mix-popup-panel.png',
                 'popup-field.png','mix-popup-field.png','popup-selected-close.png'):
    assert not (skins/obsolete).exists(), obsolete
refs=set()
def image_refs(node):
    if isinstance(node,dict):
        for value in node.values(): image_refs(value)
    elif isinstance(node,list):
        for value in node: image_refs(value)
    elif isinstance(node,str) and node.endswith('.png'): refs.add(node)
image_refs(page)
rgba_bytes=0
for name in refs:
    with Image.open(skins/name) as image: rgba_bytes+=image.width*image.height*4
assert rgba_bytes < 4_100_000, f'Decoded image budget exceeded: {rgba_bytes}'
print(f'Referenced image RGBA estimate: {rgba_bytes/1048576:.2f} MiB (host overhead excluded)')

qlinks = json.loads((skins/'Q-Links.json').read_text())
mapping = qlinks['Screen Mode Q-Links']['map'][0]
assert mapping['Bank Direction']=='RowTopDown'
assert [mapping['Q-Links'][f'Q-Link {q}'] for q in (13,14,15,16,9,10,11)]==[3,1,2,0,4,5,6]
background = Image.open(skins/'artwork-background.png').convert('RGBA')
assert background.size==(1280,628)
reference = Image.open(root/'artwork-input/freqheads/user-reference.png').convert('RGBA').resize((1280,628),Image.Resampling.LANCZOS)
assert np.array_equal(np.asarray(reference)[:185],np.asarray(background)[:185]), 'Supplied header/brand artwork changed'
# Endpoints for human review: same live value position, no baked slider remnants.
contact = Image.new('RGBA',(300,5*70),'#160c1d')
f = ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial Bold.ttf',31)
for row,percent in enumerate((0,25,50,75,100)):
    crop=background.crop((950,525,1250,595))
    ImageDraw.Draw(crop).text((192,39),f'{percent}%',font=f,anchor='mm',fill='#ffed00')
    contact.alpha_composite(crop,(0,row*70))
contact.save(Path(environ.get('TEST_AUDIO_DIR', str(root)))/'mix-regression-preview.png')
print('PASS FreqHeads live controls, 4 captioned choices and live Mix slider, no close-X controls, native rotating metal knobs, meter-aligned unnumbered fader marks, +6 dB peak-only red overlays, Q-Links and original branding')
