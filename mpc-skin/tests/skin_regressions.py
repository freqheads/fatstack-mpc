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
opener_data=opener['componentData']['data']
assert opener_data['onImage']==opener_data['offImage']=='oversampling-open.png'
with Image.open(skins/'oversampling-open.png') as image:
    assert image.size==(184,59)
    alpha=np.asarray(image.convert('RGBA'))[...,3]
    assert alpha[18:42,132:160].max()==255 and not alpha[:,:132].any()
assert not any(e['componentData']['name']=='arrow' for e in osdef['componentsData'])
assert bounds(os)==(94,535,416,59) and bounds(opener)==(232,0,184,59)
assert opener['bounds']['acceptsHWFocus']=='No'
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
    assert row['componentData']['type']=='Button'
    data=row['componentData']['data']
    assert data['buttonId']==index and data['numButtonsInGroup']==4 and data['handleName']=='Data'
    assert data['onImage']!=data['offImage'] and data['onImage']!='touch-transparent.png'
    off=Image.open(skins/data['offImage']).convert('RGBA')
    on=Image.open(skins/data['onImage']).convert('RGBA')
    assert off.size==on.size==(184,44) and off.tobytes()!=on.tobytes()
    assert np.count_nonzero((np.asarray(off)[8:36,42:96,:3]>220).all(axis=2))>10
    # Use the native radio Button's own selected image, not a nested alias condition.
    assert not row['bounds'].get('additionalInvalidatingHandles')
    # The selected radio row's separate target still closes without changing the choice.
    assert bounds(target)==bounds(row) and binding(target)=={'Data':'Parameter 15'}
    assert target['componentData']['type']=='Button'
    assert target['componentData']['data']['buttonId']==0 and target['componentData']['data']['numButtonsInGroup']==2
    selected_data=target['componentData']['data']
    assert selected_data['onImage']==selected_data['offImage']==data['onImage'], 'The topmost selected-row target must paint the highlight itself'
    assert target['bounds']['showWhenDataModelInvalid']=='Hide'
    assert target['bounds']['additionalInvalidatingHandles']==[f'IndexedEnabling/{index}/4/Parameter 4']
    for later in items[items.index(row)+1:]:
        if later is target:continue
        assert not intersects(bounds(row),bounds(later)), 'A later widget swallows a choice-row tap'
# Native panel decorations cannot intercept the full-sized popup controls.
for name,size in [('os panel',(204,260)),('mix panel',(420,200))]:
    panel=defs[name]
    assert panel['ignoreMousePresses'] is True and len(panel['componentsData'])==1
    artwork=panel['componentsData'][0]
    assert artwork['componentData']['type']=='Image' and bounds(artwork)[2:]==size
    im=Image.open(skins/artwork['componentData']['data']['image']).convert('RGBA')
    assert im.size==size and np.count_nonzero((np.asarray(im)[:40,:,:3]>220).all(axis=2))>30

auto = children['Auto Gain']
assert auto['componentData']['type']=='auto gain control'
auto_members=defs[auto['componentData']['type']]['componentsData']
switch=next(e for e in auto_members if e['componentData']['type']=='Button')
assert switch['bounds']['acceptsHWFocus']=='No' and not binding(switch)
button = switch['componentData']['data']
assert button['buttonId']==1 and button['numButtonsInGroup']==1 and button['handleName']=='Data'
for key in ('onImage','offImage'):
    assert Image.open(skins/button[key]).size==bounds(switch)[2:]
assert (skins/button['onImage']).read_bytes() != (skins/button['offImage']).read_bytes()

# Native knobs share a static metal body and continuously rotated pointer.
for name in ('FATNESS','COLOR','GAIN'):
    d = defs[children[name]['componentData']['type']]
    members=[e for e in d['componentsData'] if not e['componentData']['name'].startswith('wheel focus edge ')]
    assert [e['componentData']['name'] for e in members]==['metal face','ring','live knob','value']
    metal, ring, k, label=members
    # The editable surface must be above every decorative element in its hit area.
    assert not any(intersects(bounds(k),bounds(e)) for e in members[members.index(k)+1:])
    assert metal['componentData']['type']=='Image' and bounds(metal)==bounds(k)==(0,0,244,244)
    assert k['componentData']['type']=='Knob'
    data=k['componentData']['data']
    assert data['knobType']=='RotatingImage' and data['version']==4
    assert data['foregroundImage']=='knob-pointer.png' and data['backgroundImage']=='touch-transparent.png'
    assert data['imageScale']==1 and data['dragOrientation']=='Vertical'
    assert bounds(k)==(0,0,244,244) and bounds(ring)==(0,0,244,244)
    body=Image.open(skins/metal['componentData']['data']['image']).convert('RGBA')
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
# Rebuild the complete native-size ring from its disjoint, cropped tiles.
frames=[Image.new('RGBA',(244,244)) for _ in range(65)]
coverage=np.zeros((244,244),dtype=np.uint8)
assert 1<len(ring['componentsData'])<=32
for tile in ring['componentsData']:
    assert tile['componentData']['type']=='Image' and tile['bounds']['acceptsHWFocus']=='No'
    data=tile['componentData']['data']
    assert data['imageType']=='FilmStrip' and data['numFrames']==65
    x,y,w,h=bounds(tile)
    sheet=Image.open(skins/data['image']).convert('RGBA')
    assert sheet.size==(w,h*65), 'Ring tiles must render 1:1, without enlargement'
    coverage[y:y+h,x:x+w]+=1
    for i,frame in enumerate(frames):
        frame.paste(sheet.crop((0,i*h,w,(i+1)*h)),(x,y))
assert coverage.max()==1, 'Overlapping tiles double-blend ring edges'
assert hashlib.sha256(b''.join(f.tobytes() for f in frames)).hexdigest()=='f6dd37d032c9a197e2c16fd1808719b85a0ce6e8ce41e6f323ee45480aa15aa5'
assert not np.asarray(frames[0])[...,3].any()
assert np.asarray(frames[64])[...,3].sum()>np.asarray(frames[32])[...,3].sum()>0

# Footer labels belong to the same focusable group as their value/toggle.
for name,expected,child_name,expected_child in [
    ('Oversampling',(94,535,416,59),'open popup',(232,0,184,59)),
    ('Auto Gain',(612,538,260,52),'Auto Gain switch',(171,4,85,44)),
    ('Mix',(993,540,230,49),'open Mix popup',(69,0,161,49))]:
    group=children[name]
    assert bounds(group)==expected
    d=defs[group['componentData']['type']]
    target=next(e for e in d['componentsData'] if e['componentData']['name']==child_name)
    assert bounds(target)==expected_child
    # A label tap hits the parent (selects the wheel target) without hitting the popup/toggle.
    assert expected_child[0]>40 and not intersects((40,expected[3]//2,1,1),bounds(target))
    frame=Image.open(skins/d['backgroundData']['focussed']['image']).convert('RGBA')
    assert frame.size==expected[2:]
    assert frame.getchannel('A').getbbox()==(1,1,expected[2]-1,expected[3]-1)
    assert any(a['onAction']=='Mouse Down' and a['handler']=='Q-Link' and a['handleName']=='Data'
               for a in d['actions'])

# The reference has no extra OUTPUT title or fader number scale. Unnumbered
# guide ticks share the OUT meter rows; the readout still shows actual gain.
assert 'Output header' not in children and not (skins/'output-header.png').exists()
output = children['Output']
assert output['componentData']['type']=='output fader'
od = [e for e in defs['output fader']['componentsData'] if not e['componentData']['name'].startswith('wheel focus edge ')]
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

# The shared column strips must reconstruct every pixel of the original meters.
# Frozen hashes were acquired from both former full-width 65-frame strips.
def led_frames(definition):
    d=defs[definition]
    assert d['ignoreMousePresses'] is True and not d['actions']
    entries=d['componentsData']
    column=entries[-1]
    data=column['componentData']['data']
    assert column['componentData']['type']=='Image' and data['imageType']=='FilmStrip'
    assert data['numFrames']==65 and data['handleName']=='Data'
    assert bounds(column)==(1,0,22,226) and column['bounds']['acceptsHWFocus']=='No'
    assert not column['bounds'].get('additionalInvalidatingHandles')
    sheet=Image.open(skins/data['image']).convert('RGBA')
    assert sheet.size==(1,226*65)
    result=[]
    for frame in range(65):
        image=Image.new('RGBA',(24,226))
        if len(entries)==2:
            backing=entries[0]
            assert bounds(backing)==(0,0,24,226)
            pixel=Image.open(skins/backing['componentData']['data']['image']).convert('RGBA')
            assert pixel.size==(24,226) and pixel.getpixel((0,0))==(8,9,8,255)
            image.alpha_composite(pixel.resize((24,226)))
        strip=sheet.crop((0,frame*226,1,(frame+1)*226)).resize((22,226),Image.Resampling.NEAREST)
        image.alpha_composite(strip,(1,0))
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
assert any(e['componentData']['type']=='Label' and e['componentData']['data'].get('type')=='Value' for e in mix['componentsData'])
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
assert slider['componentData']['name']=='Mix slider' and slider['componentData']['type']=='mix popup slider' and not binding(slider)
assert slider['bounds']['acceptsHWFocus']=='Yes'
thumb=next(e for e in defs['mix popup slider']['componentsData'] if e['componentData']['type']=='Slider')
assert thumb['bounds']['acceptsHWFocus']=='No' and not binding(thumb)
assert thumb['componentData']['data']['direction']=='Horizontal'
assert thumb['componentData']['data']['sliderType']=='TrackAndThumb'
assert mc[2]['componentData']['data']['type']=='Value' and not intersects(bounds(mc[2]),bounds(slider)), 'Mix value swallows slider touches'
sw,sh=bounds(slider)[2:]
data=thumb['componentData']['data']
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
                 'meter-live.png','meter-clip.png',
                 'popup-field.png','mix-popup-field.png','popup-selected-close.png','knob-ring.png'):
    assert not (skins/obsolete).exists(), obsolete
# The focus owner paints its own native background, with no extra parameter
# or focus-gated child images underneath the controls.
focus_defs={children[n]['componentData']['type'] for n in controls}|{'mix popup slider'}
for name in focus_defs:
    definition=defs[name]
    assert not any(e['componentData']['name'].startswith('wheel focus edge ') for e in definition['componentsData'])
    bg=definition['backgroundData']
    assert bg['unfocussed']['image']=='' and bg['focussed']['image']
    frame=Image.open(skins/bg['focussed']['image']).convert('RGBA')
    width,height=frame.size
    expected=np.zeros((height,width),dtype=bool)
    left,right,stroke=(6,99,2) if name=='output fader' else (1,width-2,3)
    expected[1:1+stroke,left:right+1]=True
    expected[height-1-stroke:height-1,left:right+1]=True
    expected[1:height-1,left:left+stroke]=True
    expected[1:height-1,right+1-stroke:right+1]=True
    pixels=np.asarray(frame)
    assert np.array_equal(pixels[...,3]>0,expected), name+' outline geometry changed'
    assert (pixels[expected]==(255,178,0,255)).all(), name+' outline colour changed'
    if name=='output fader':
        assert frame.size==(148,230) and frame.getchannel('A').getbbox()==(6,1,100,229)
        assert bounds(children['Output'])==(1130,218,148,230), 'Outline change must not shrink the touch target'
    assert any(a['onAction']=='Mouse Down' and a['handler']=='Q-Link' and a['handleName']=='Data'
               for a in definition['actions']), f'{name} does not select its bound wheel target'

# Reject the component shapes that failed in the device candidate.
for definition in [*defs.values(),page['tabs'][0]['componentDefinition']]:
    for e in definition['componentsData']:
        assert e['componentData']['type'] not in ('HaloDisplay','Focus')
        data=e['componentData']['data']
        if e['componentData']['type']=='Image':
            assert data['image'], 'Colour-only Image widgets do not draw on the tested MPC'
            if data['imageType']=='Regular':
                assert Image.open(skins/data['image']).size==bounds(e)[2:], 'Static artwork must match native screen dimensions'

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
assert rgba_bytes < 9_300_000, f'Decoded image budget exceeded: {rgba_bytes}'
print(f'Referenced image RGBA estimate: {rgba_bytes/1048576:.2f} MiB (host overhead excluded)')

qlinks = json.loads((skins/'Q-Links.json').read_text())
mapping = qlinks['Screen Mode Q-Links']['map'][0]
assert mapping['Bank Direction']=='RowTopDown'
assert [mapping['Q-Links'][f'Q-Link {q}'] for q in (13,14,15,16,9,10,11)]==[3,1,2,0,4,5,6]
background = Image.open(skins/'artwork-background.png').convert('RGBA')
assert background.size==(1280,628)
# Left border stops at the actual baked label glyphs, with no empty pill padding.
art=np.asarray(background)[...,:3].astype(int)
for name,value_left in [('Oversampling',326),('Auto Gain',783),('Mix',1062)]:
    group=children[name]
    gx,gy,gw,gh=bounds(group)
    crop=art[550:578,gx:value_left]
    white=(crop.min(axis=2)>80)&((crop.max(axis=2)-crop.min(axis=2))<25)
    ys,xs=np.where(white)
    label_left=gx+int(xs.min())
    frame=Image.open(skins/defs[group['componentData']['type']]['backgroundData']['focussed']['image']).convert('RGBA')
    first=np.flatnonzero(np.asarray(frame)[10,:,3]>0)
    assert gx+int(first.min())+3==label_left, f'{name} outline does not meet the label edge'

artwork = root/'artwork-input/freqheads'
reference = Image.open(artwork/'user-reference.png').convert('RGBA')
with Image.open(artwork/'freqheads-waveform.png') as waveform:
    assert waveform.size == (75, 79)
    reference.paste(waveform, (1335, 44))
reference = reference.resize((1280,628),Image.Resampling.LANCZOS)
assert np.array_equal(np.asarray(reference)[:185],np.asarray(background)[:185]), 'Header and updated FreqHeads artwork differ from the source'
# Endpoints for human review: same live value position, no baked slider remnants.
contact = Image.new('RGBA',(300,5*70),'#160c1d')
f = ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial Bold.ttf',31)
for row,percent in enumerate((0,25,50,75,100)):
    crop=background.crop((950,525,1250,595))
    ImageDraw.Draw(crop).text((192,39),f'{percent}%',font=f,anchor='mm',fill='#ffed00')
    contact.alpha_composite(crop,(0,row*70))
contact.save(Path(environ.get('TEST_AUDIO_DIR', str(root)))/'mix-regression-preview.png')
print('PASS FreqHeads live controls, 4 captioned choices and live Mix slider, no close-X controls, native rotating metal knobs, meter-aligned unnumbered fader marks, +6 dB peak-only red overlays, Q-Links and updated branding')
