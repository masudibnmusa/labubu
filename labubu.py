#!/usr/bin/python3
import shutil, subprocess, threading, urllib.request
import random, json, os, re, sys, time, tempfile, math
from pathlib import Path
from datetime import datetime

WINDOWS = sys.platform=='win32'
home = Path.home()
cache = home/'.cache/labubu-claude.json'

def remaining(pair):
    used, reset = pair
    if isinstance(used,(int,float)) and 0 <= used <= 100 and isinstance(reset,(int,float)) and reset > time.time():
        return f'{100-used:.0f}%'
    return '—'

def claude(data):
    limits = data.get('rate_limits') or {}
    pairs = []
    for key in ('five_hour','seven_day'):
        window = limits.get(key) or {}
        pairs.append([window.get('used_percentage'),window.get('resets_at')])
    if limits:
        cache.parent.mkdir(exist_ok=True)
        with tempfile.NamedTemporaryFile('w',dir=cache.parent,delete=False) as f:
            json.dump(pairs,f)
        try: os.replace(f.name,cache)
        except PermissionError: os.unlink(f.name)  # Windows: the panel is reading it; the next update will do
    print('Labubu  ·  5h '+remaining(pairs[0])+' left  ·  7d '+remaining(pairs[1])+' left')

empty = [[None,None],[None,None]]
def codex():
    root = Path(os.getenv('CODEX_HOME',home/'.codex'))/'sessions'
    files = sorted(root.glob('*/*/*/*.jsonl'),key=lambda p:p.stat().st_mtime,reverse=True)
    # shortcut: inspect recent tails only, widen if long tool outputs hide the latest report
    for path in files[:6]:
        with path.open('rb') as f:
            f.seek(max(0,path.stat().st_size-524288))
            for line in reversed(f.read().splitlines()):
                if b'"rate_limits"' not in line: continue
                try:
                    event = json.loads(line)
                except (ValueError,UnicodeError): continue
                payload = event.get('payload')
                if not isinstance(payload,dict) or payload.get('type')!='token_count': continue
                limits = payload.get('rate_limits') or {}
                if limits.get('limit_id','codex')!='codex' or not limits.get('primary'): continue
                windows = {w.get('window_minutes'): [w.get('used_percent'),w.get('resets_at')] for w in (limits.get('primary'),limits.get('secondary')) if w}
                return [windows.get(n,[None,None]) for n in (300,10080)]
    return empty

# Never send the local token through a proxy from http_proxy.
local = urllib.request.build_opener(urllib.request.ProxyHandler({}))
def antigravity():
    """Return (limits row, [[family, used %, reset], ...], current family or None)."""
    # Antigravity keeps model quotas in its running language server. Its daemon
    # file holds the local port and the token its own tools use to connect.
    # shortcut: undocumented API, verified with Antigravity 2.43.1; recheck if the row goes blank after an update.
    for path in sorted((home/'.gemini/antigravity/daemon').glob('hub_*.json')):
        try:
            hub = json.loads(path.read_text(encoding='utf-8'))
            request = urllib.request.Request(
                f"http://127.0.0.1:{int(hub['httpPort'])}/exa.language_server_pb.LanguageServerService/GetUserStatus",
                data=b'{"metadata":{"ideName":"antigravity","extensionName":"antigravity","locale":"en"}}',
                headers={'Content-Type':'application/json','Connect-Protocol-Version':'1',
                         'X-Codeium-Csrf-Token':hub['csrfToken']})
            with local.open(request,timeout=2) as response:
                data = json.load(response)['userStatus']['cascadeModelConfigData']
            configs, groups = data['clientModelConfigs'], data.get('groupedModels',{})
        except (OSError,ValueError,KeyError,TypeError): continue  # a stale file from a closed Antigravity
        try:
            selected = re.search(r'last_selected_agent_model:\s*(\S+)',(home/'.gemini/antigravity/antigravity_state.pbtxt').read_text(encoding='utf-8',errors='replace'))[1]
        except (OSError,TypeError): selected = None
        families, current = {}, None
        for m in configs:
            quota = m.get('quotaInfo',{})
            if 'resetTime' not in quota: continue
            # Variants like "gemini-4-neon-high" share the family "gemini-4-neon" in groupedModels.
            base = m.get('modelId','').rsplit('-',1)[0]
            name = groups[base]['displayName'] if base in groups else m.get('label','?')
            # Protobuf JSON leaves out zero, so a missing fraction means the quota is used up.
            used = 100-100*quota.get('remainingFraction',0)
            reset = datetime.fromisoformat(quota['resetTime'].replace('Z','+00:00')).timestamp()
            if name not in families or used > families[name][1]: families[name] = [name,used,reset]
            if m.get('modelOrAlias',{}).get('model') == selected: current = name
        if not families: continue
        shown = families[current] if current else max(families.values(),key=lambda f:f[1])
        return [shown[1:],[None,None]], list(families.values()), current
    return empty, [], None

if __name__=='__main__' and '--claude' in sys.argv:
    sys.stdout.reconfigure(encoding='utf-8')  # Claude Code uses UTF-8 on Windows too
    claude(json.load(sys.stdin.buffer))
    sys.exit()

import cairo
if WINDOWS:
    import labubu_win
    from labubu_win import Gtk,Gdk,GLib,GdkPixbuf
else:
    os.environ['GDK_BACKEND']='x11'
    import gi
    gi.require_version('Gtk','3.0')
    from gi.repository import Gtk,Gdk,GLib,GdkPixbuf
rows = [empty,empty,empty]
# Antigravity per-model quotas: [[family, used %, reset], ...] and the selected family.
models, current_model = [], None
def refresh():
    global current_model
    try: rows[0]=codex()
    except OSError: rows[0]=empty
    try: rows[1]=json.loads(cache.read_text())
    except (OSError,ValueError): rows[1]=empty
    try: rows[2],models[:],current_model=antigravity()
    except (ValueError,TypeError): rows[2],models[:],current_model=empty,[],None
    return True

def ram_usage():
    if WINDOWS: return labubu_win.ram_usage()
    fields = {}
    for line in Path('/proc/meminfo').read_text().splitlines():
        key, _, value = line.partition(':')
        if key in ('MemTotal', 'MemAvailable'):
            fields[key] = int(value.split()[0]) * 1024
    total = fields['MemTotal']
    return total - fields['MemAvailable'], total

def disk_usage():
    disk = shutil.disk_usage(os.getenv('SystemDrive','C:')+'\\' if WINDOWS else '/')
    return disk.used, disk.total

def vram_usage():
    if shutil.which('nvidia-smi'):
        output = subprocess.check_output([
            'nvidia-smi', '--query-gpu=memory.used,memory.total',
            '--format=csv,noheader,nounits'], text=True, timeout=1.5,
            stderr=subprocess.DEVNULL,
            creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))  # no console flash on Windows
        used, total = map(int, output.splitlines()[0].split(','))
        return used * 2**20, total * 2**20
    if WINDOWS: return labubu_win.vram_usage()
    cards = Path('/sys/class/drm').glob('card*/device/mem_info_vram_total')
    totals = [(int(p.read_text()), p) for p in cards]
    total, path = max(totals)
    return int(path.with_name('mem_info_vram_used').read_text()), total

def sample(reader):
    try:
        used, total = reader()
        if 0 <= used <= total and total > 0:
            return used, total
    except (OSError, ValueError, KeyError, IndexError, subprocess.SubprocessError):
        pass
    return None

def countdown(reset):
    seconds=max(0,int(reset-time.time()))
    days,hours,minutes=seconds//86400,seconds%86400//3600,seconds%3600//60
    return f'{days}d {hours}h' if days else f'{hours}h {minutes:02d}m' if hours else f'{minutes}m'

def capacity(pair):
    if pair is None:
        return '—'
    used, total = pair
    digits = 0 if total >= 100*2**30 else 1
    return f'{used / 2**30:.{digits}f} / {total / 2**30:.{digits}f} GiB'

hardware = [None]*3

def sprites(name,rows,cutoff):
    sheet=GdkPixbuf.Pixbuf.new_from_file_at_scale(str(Path(__file__).with_name(name)),720,180*rows,False)
    pixels=bytearray(sheet.get_pixels())
    for i in range(3,len(pixels),4):
        alpha=pixels[i]
        if alpha<cutoff: pixels[i-3:i+1]=bytes(4)
        elif name=='walk.png': pixels[i]=min(255,(alpha-cutoff)*10)
    sheet=GdkPixbuf.Pixbuf.new_from_bytes(GLib.Bytes.new(bytes(pixels)),GdkPixbuf.Colorspace.RGB,True,8,720,180*rows,720*4)
    return [sheet.new_subpixbuf(i%4*180,i//4*180,180,180) for i in range(4*rows)]

walker=sprites('walk.png',3,220)[0]
FPS=60
# Each 200 x 208 cell is one frame, ordered by clip in the motion sheet.
sheet=GdkPixbuf.Pixbuf.new_from_file(str(Path(__file__).with_name('motion.png')))
motion=[sheet.new_subpixbuf(i%16*200,i//16*208,200,208) for i in range(261)]
turn_steps=range(45)
sit_down=(tuple(range(45,82)),tuple(range(82,119)))
curl_up=tuple(range(119,192))
wake_up=range(192,254)


def paw(phase, stride, stance):
    # Counter the body's travel during contact. Lift and recover only in swing.
    swing=max(0,(phase-stance)/(1-stance))
    travel=stride*(phase-stance/2-swing*swing*(3-2*swing))
    return travel,math.sin(math.pi*swing)**2

def walk(c,distance,stride):
    cycle=distance/stride
    phase=cycle%1
    beat=math.tau*phase
    # Load each shoulder after contact. The pelvis follows the hind footfalls.
    load=2*beat-.85
    shoulder=2.1*math.cos(load)
    pelvis=1.8*math.cos(load+.88*math.pi)
    pitch=math.atan2(pelvis-shoulder,56)
    sway=1.6*math.sin(beat-.4)

    def torso():
        c.translate(79+sway,108+shoulder)
        c.rotate(pitch)
        c.translate(-79,-108)

    zoom=abs(c.get_matrix().xx)
    def leg(hind,far):
        offset=(.5 if far else 0)+(.22 if hind else 0)
        shift,lift=paw((phase+offset)%1,stride,.61)
        shift=(round(distance*zoom)-round((distance-shift)*zoom))/zoom
        hip=135 if hind else 79
        root=115+pelvis if hind else 114+shoulder
        x=hip+shift-(0 if hind else 5)
        # Move the upper leg with the body, leaving the planted paw in world space.
        hip+=sway+(.9 if hind else 2.1)*math.sin(beat+offset*math.tau)
        y=165-4*far-lift*14
        # The rear hock folds toward the tail, the front wrist folds under the chest.
        joint=hip+.47*shift+(9 if hind else 2)+lift*(3 if hind else 8)
        knee=hip+.24*shift+(-12 if hind else 3)-lift*5
        h=y-16
        shade=cairo.LinearGradient(0,root-9,0,y+6)
        colors=('aa607d','c57d99','eab7c8') if far else ('f493ad','f7a4bd','fff2f4')
        for stop,color in zip((0,.55,1),colors):
            shade.add_color_stop_rgb(stop,*(v/255 for v in bytes.fromhex(color)))
        c.save()
        c.move_to(hip-16,root)
        if hind:
            c.curve_to(hip-12,root-23,hip+14,root-24,hip+16,root)
        else:
            c.curve_to(hip-10,root-10,hip+7,root-18,hip+15,root-4)
        c.curve_to(joint+10,h-6,x+11,y-7,x+8,y)
        c.curve_to(x+6,y+8,x+1,y+8,x-7,y+7)
        c.curve_to(x-16,y+7,x-19,y-2,x-7,y-5)
        c.curve_to(joint-10,h-6,knee-15,root+17,hip-16,root)
        c.close_path()
        outline=c.copy_path()
        c.set_source(shade); c.fill_preserve()
        c.save(); c.clip()
        c.set_line_width(5)
        c.set_source_rgba(1,.94,.95,.34 if not far else .13)
        if not hind:
            c.move_to(joint-23,h-6); c.rel_curve_to(10,-5,27,-6,44,1); c.stroke()
        c.set_source_rgba(.71,.28,.46,.18)
        c.set_line_width(8)
        c.move_to(hip+13,root-3); c.curve_to(joint+10,h-6,x+11,y-7,x+8,y); c.stroke()
        c.restore()
        c.append_path(outline)
        edge=cairo.LinearGradient(0,root-1,0,root+14)
        edge.add_color_stop_rgba(0,.32,.14,.23,0)
        edge.add_color_stop_rgba(1,.32,.14,.23,.9)
        c.set_source(edge); c.set_line_width(.9); c.stroke()
        c.restore()
        for toe in (-10,-6):
            c.move_to(x+toe,y+6)
            c.rel_curve_to(-2,-2,-1,-5,1,-6)
        c.set_line_width(.65); c.set_source_rgba(.52,.25,.36,.65); c.stroke()
    leg(True,True); leg(False,True)
    c.save()
    torso()
    # Swing the plume around the base, with a slower rhythm than the feet.
    c.save()
    c.translate(152,99); c.rotate(.09*math.sin(beat-.95)-.6*pitch); c.translate(-152,-99)
    c.rectangle(128,20,62,78); c.clip()
    Gdk.cairo_set_source_pixbuf(c,walker,10,14); c.paint()
    c.restore()
    c.move_to(58,96); c.line_to(128,84); c.line_to(128,94)
    c.line_to(169,94); c.line_to(169,101)
    c.line_to(150,111); c.curve_to(143,141,87,146,63,126)
    c.line_to(54,111); c.close_path(); c.clip()
    Gdk.cairo_set_source_pixbuf(c,walker,10,14); c.paint()
    c.restore()
    leg(True,False); leg(False,False)
    # Blend the original fur over the moving shoulders and haunches.
    c.save(); torso()
    c.move_to(54,99); c.line_to(150,92); c.line_to(148,128)
    c.line_to(66,128); c.line_to(54,111); c.close_path(); c.clip()
    mask=cairo.LinearGradient(0,108,0,128)
    mask.add_color_stop_rgba(0,0,0,0,1)
    mask.add_color_stop_rgba(1,0,0,0,0)
    Gdk.cairo_set_source_pixbuf(c,walker,10,14); c.mask(mask)
    c.restore()

    # The neck absorbs the shoulder roll so her gaze stays relatively level.
    c.save()
    c.translate(79+.75*sway,99+.44*shoulder)
    c.rotate(.023*math.sin(load-.55))
    c.translate(-79,-99)
    c.move_to(10,15); c.line_to(104,15); c.line_to(104,91)
    c.curve_to(94,99,76,113,55,108)
    c.line_to(10,104); c.close_path(); c.clip()
    Gdk.cairo_set_source_pixbuf(c,walker,10,14); c.paint()
    c.restore()

def progress(f):
    # Accelerate and brake over the first and last 12% of each walk.
    ramp=.12
    if f<ramp: return f*f/(2*ramp*(1-ramp))
    if f>1-ramp: return 1-progress(1-f)
    return (f-ramp/2)/(1-ramp)

def fury(c,t,rage):
    # Drawn over the idle sprite. rage grows from 0 at 90% RAM to 1 at 95%.
    def ink(s,a=1): c.set_source_rgba(*(v/255 for v in bytes.fromhex(s)),a)
    for x,y in ((78,66),(132,62)):
        flush=cairo.RadialGradient(x,y,0,x,y,11)
        flush.add_color_stop_rgba(0,1,.2,.3,.3+.3*rage)
        flush.add_color_stop_rgba(1,1,.2,.3,0)
        c.set_source(flush); c.arc(x,y,11,0,math.tau); c.fill()
    # Lower each upper lid along a slant, inner corners lowest, for a frown.
    for (ex,ey),(x0,y0,x1,y1) in (((89,55),(77,47.5,100,54.5)),((120,53),(109,52.5,132,45.5))):
        c.save(); c.arc(ex,ey,10.5,0,math.tau); c.clip()
        c.move_to(x0,y0-12); c.line_to(x0,y0); c.line_to(x1,y1); c.line_to(x1,y1-12)
        ink('faa8be'); c.fill()
        c.restore()
        c.move_to(x0,y0); c.line_to(x1,y1)
        ink('3a1626'); c.set_line_width(2.2); c.set_line_cap(cairo.LINE_CAP_ROUND); c.stroke()
    # A pulsing anger mark beside the right ear.
    c.save()
    c.translate(155,32); c.scale(*(2*[1+(.1+.1*rage)*math.sin(t*9)]))
    for k in range(4):
        c.save(); c.rotate(k*math.pi/2)
        c.move_to(2.5,-7.5); c.curve_to(2.5,-3,3,-2.5,7.5,-2.5)
        c.restore()
    ink('ff3b52'); c.set_line_width(2.6); c.stroke()
    c.restore()

def on_antigravity(x,y):
    # The Antigravity limits row, in unzoomed panel coordinates.
    return 10<=x<=194 and 176<=y<=214

def draw(widget,c,t=None,expanded=False,pose="idle",distance=0,transition=None,stride=96,angry=None,view='limits'):
    c.set_operator(cairo.OPERATOR_CLEAR)
    c.paint()
    c.set_operator(cairo.OPERATOR_OVER)
    def ink(s): c.set_source_rgb(*(v/255 for v in bytes.fromhex(s)))
    def box(x,y,w,h,r,color):
        c.new_path()
        for i,(a,b) in enumerate(((x+w-r,y+r),(x+w-r,y+h-r),(x+r,y+h-r),(x+r,y+r))):
            c.arc(a,b,r,(i-1)*math.pi/2,i*math.pi/2)
        ink(color); c.fill()
    def label(x,y,s,color,size,bold=True,align=.5):
        ink(color)
        if WINDOWS: labubu_win.set_font(c,size,bold)
        else: c.select_font_face('DejaVu Sans',0,int(bold)); c.set_font_size(size)
        c.move_to(x-c.text_extents(s).x_advance*align,y); c.show_text(s)
    def meter(x,y,length,fraction,color):
        box(x,y,length,4,2,'3a3450')
        if fraction>0: box(x,y,max(4,length*fraction),4,2,color)
    dark='242138'
    t=time.monotonic() if t is None else t
    y=0
    if transition is not None:
        sprite=motion[transition]
    elif pose=='sleep':
        sprite=motion[191]
        y=1.6*math.sin(t*1.6)
        for a,b,size in [(120,54,12),(136,39,15),(153,22,18)]:
            label(a,b+4*math.sin(t*2+a*.08),'z','b983bd',size)
    else:
        blink=max(0,1-abs(t%4.6-.1)*10)
        if angry is not None: blink=0
        sprite=motion[254+round(6*blink)]
        y=1.2*math.sin(t*2)
    c.save()
    if transition is None and pose=='right':
        c.translate(200,0); c.scale(-1,1)
    if transition is None and pose in ('left','right'):
        walk(c,distance,stride)
    else:
        if transition is None and pose in ('sleep','idle'):
            # Keep the bottom edge on the ground as the chest rises.
            c.translate(0,y)
            c.scale(1,1-y/168)
            y=0
        if transition is None and pose=='idle' and angry is not None:
            c.translate((.6+1.4*angry)*math.sin(t*38),0)
        Gdk.cairo_set_source_pixbuf(c,sprite,0,y)
        c.paint()
        if transition is None and pose=='idle' and angry is not None: fury(c,t,angry)
    c.restore()
    if not expanded: return
    box(4,78,192,266,20,'976483'); box(6,80,188,262,18,dark)
    muted,low='a59fc4','ff7a85'
    if view=='models':
        label(18,98,'‹  ANTIGRAVITY MODELS',muted,9,align=0)
        if not models: label(100,200,'Open Antigravity to see models',muted,10,False)
        # shortcut: room for 8 model families; scroll or shrink rows if Antigravity offers more.
        for i,(name,used,reset) in enumerate(models[:8]):
            y=122+i*28
            mine=name==current_model
            if mine: box(10,y-13,180,27,8,'332c4c')
            label(18,y,name,'8ab4f8' if mine else 'fffaff',10.5,mine,align=0)
            left=remaining([used,reset])
            share=(100-used)/100 if left!='—' else 0
            label(182,y,left,muted if left=='—' else 'fffaff' if share>=.15 else low,11,align=1)
            meter(18,y+5,122,share,'8ab4f8' if share>=.15 else low)
            if left!='—': label(182,y+10,countdown(reset),muted,8.5,False,align=1)
        return
    label(18,98,'LIMITS LEFT',muted,9,align=0)
    for x,s in zip((122,164),('5H','7D')): label(x,98,s,muted,9)
    for i,(name,color) in enumerate((('Codex','82edd0'),('Claude','ffb391'),('Antigravity','8ab4f8'))):
        y=120+i*36
        label(18,y+3,name,color,12,align=0)
        for x,p in zip((122,164),rows[i]):
            left=remaining(p)
            if left=='—':
                label(x,y,left,muted,13); meter(x-17,y+5,34,0,color)
                continue
            share=(100-p[0])/100
            # Fewer than 15% left: warn in red.
            label(x,y,left,'fffaff' if share>=.15 else low,13)
            meter(x-17,y+5,34,share,color if share>=.15 else low)
            label(x,y+18,countdown(p[1]),muted,9,False)
    # Under "Antigravity": the selected model, and a hint that the row opens the model list.
    if current_model:
        c.save(); c.rectangle(0,0,98,400); c.clip()
        label(18,210,current_model,muted,8,False,align=0)
        c.restore()
    label(189,195,'›',muted,13)
    box(18,220,164,1,.5,'3f3856')
    label(18,237,'PC USAGE',muted,9,align=0)
    for i,(name,color) in enumerate((('RAM','90caff'),('Disk','ffb3d0'),('VRAM','c1abff'))):
        y=255+32*i
        pair=hardware[i]
        label(18,y,name,color,11,align=0)
        label(182,y,capacity(pair),muted,9,False,align=1)
        fraction=pair[0]/pair[1] if pair else 0
        hot=fraction>=.9
        meter(18,y+6,132,fraction,low if hot else color)
        label(182,y+11,f'{fraction:.0%}' if pair else '—',(low if hot else 'fffaff') if pair else muted,10,align=1)

size_file=Path(GLib.get_user_config_dir())/'labubu'/'size'

def start():
    w=Gtk.Window()
    w.set_title('Labubu'); w.set_decorated(False); w.set_keep_above(True)
    w.set_skip_taskbar_hint(True); w.set_app_paintable(True)
    w.set_visual(w.get_screen().get_rgba_visual())
    area=w.get_display().get_primary_monitor().get_workarea()
    expanded=False
    def fit(value,area):
        return max(5,min(value,25,area.width//20,area.height*10//348))
    try: size=fit(int(size_file.read_text()),area)
    except (OSError,ValueError): size=fit(labubu_win.default_size,area) if WINDOWS else 10
    zoom=size/10
    width,height=20*size,round(208*zoom)
    w.set_default_size(width,height)
    w.move(max(area.x,area.x+area.width-width-25),max(area.y,area.y+area.height-height-2))
    panel_shift=0
    sampling=False
    def update_hardware():
        nonlocal sampling
        if not expanded or sampling: return True
        sampling=True
        def complete(values):
            nonlocal sampling
            hardware[:]=values
            sampling=False
            w.queue_draw()
        def read():
            GLib.idle_add(complete,[sample(fn) for fn in (ram_usage,disk_usage,vram_usage)])
        threading.Thread(target=read,daemon=True).start()
        return True
    angry=None
    def check_ram():
        nonlocal angry
        pair=sample(ram_usage)
        used=pair[0]/pair[1] if pair else 0
        # Angry from 90% RAM; calm only below 88%, so she does not flicker at the edge.
        angry=max(0,min(1,(used-.9)/.05)) if used>=.9 or angry is not None and used>=.88 else None
        return True
    def refresh_soon():
        # Scanning Codex logs can take a while with many sessions: keep it off the UI thread.
        threading.Thread(target=lambda: (refresh(), GLib.idle_add(w.queue_draw)),daemon=True).start()
        return True
    origin=None
    dragging=False
    view='limits'
    pose='idle'
    until=time.monotonic()+4
    stride=96
    distance=0
    last=time.monotonic()
    sequence=[]
    def animate(steps):
        nonlocal until
        end=last
        for index in steps:
            end+=1/FPS
            sequence.append((end,index))
            until+=1/FPS
        shape()

    def tick(frame_time=None):
        nonlocal pose,until,route,distance,last,stride
        now=time.monotonic() if frame_time is None else frame_time
        last=now
        if not expanded and origin is None:
            while sequence and now+.5/FPS>=sequence[0][0]:
                sequence.pop(0)
                if not sequence: shape()
            if sequence:
                w.queue_draw()
                return True
            if pose in ('left','right'):
                x,y,dx,start,returning=route
                f=max(0,min(1,(now-start)/(until-start)))
                fraction=progress(f)
                distance=abs(dx)*fraction/zoom
                w.move(round(x+dx*fraction),y)
                if f==1:
                    right=pose=='right'
                    choice=random.random()
                    if not returning and angry is None and .25<=choice<.5 and abs(dx)>100:
                        # Retrace part of this path, keeping the turn inside the work area.
                        pose='left' if right else 'right'
                        distance=0
                        until=now+(until-start)*.65
                        animate(reversed(turn_steps) if right else turn_steps)
                        route=round(x+dx),y,round(-.65*dx),sequence[-1][0],True
                        return True
                    pose='sleep' if choice<.25 and angry is None else 'idle'
                    until=now+(random.uniform(25,60) if pose=='sleep' else random.uniform(7,20))
                    steps=sit_down[right]
                    if pose=='sleep': steps+=curl_up
                    animate(steps)
            elif pose=='sleep' and (now>=until or angry is not None):
                pose='idle'
                until=now+random.uniform(2,5)
                animate(wake_up)
            elif now>=until and angry is not None:
                # Too angry to wander: stay put until RAM drops.
                until=now+2
            elif now>=until:
                area=w.get_display().get_monitor_at_window(w.get_window()).get_workarea()
                x,y=w.get_position()
                tx=random.randint(area.x,max(area.x,area.x+area.width-width))
                dx=max(-500,min(500,tx-x))
                if not dx:
                    until=now+4
                    return True
                distance=0
                pose='left' if dx<0 else 'right'
                stride=random.uniform(84,100)
                speed=random.uniform(85,104)
                until=now+max(.5,abs(dx)/speed)
                animate(reversed(sit_down[dx>0]))
                route=x,y,dx,sequence[-1][0],False
        w.queue_draw()
        return True
    route=None
    def rect(x,y,width,height):
        return cairo.RectangleInt(*(round(v*zoom) for v in (x,y,width,height)))
    def shape():
        region=cairo.Region(rect(48,8,104,84))
        region.union(rect(4,78,192,266) if expanded else rect(55,78,128,86))
        if pose=='sleep': region=cairo.Region(rect(30,62,150,108))
        if sequence or pose in ('left','right'): region=cairo.Region(rect(16,4,168,160))
        if not sequence and pose in ('left','right'): region.union(rect(24,164,152,35))
        w.input_shape_combine_region(region)
        w.queue_draw()
    scroll_delta=0
    def scroll(_,e):
        nonlocal scroll_delta,size,zoom,width,height,pose,until,panel_shift
        if origin is not None: return True
        if e.direction==Gdk.ScrollDirection.SMOOTH:
            scroll_delta-=e.get_scroll_deltas()[2]
        elif e.direction in (Gdk.ScrollDirection.UP,Gdk.ScrollDirection.DOWN):
            scroll_delta=1 if e.direction==Gdk.ScrollDirection.UP else -1
        steps=int(scroll_delta)
        if not steps: return True
        scroll_delta-=steps
        area=w.get_display().get_monitor_at_window(w.get_window()).get_workarea()
        new=fit(size+steps,area)
        if new==size: return True
        # Keep the point under the cursor in place while the window changes size.
        x,y=e.x_root-e.x*new/size,e.y_root-e.y*new/size
        panel_shift=0
        size=new
        zoom=size/10
        width,height=20*size,round((348 if expanded else 208)*zoom)
        if pose!='sleep' or sequence:
            sequence.clear()
            pose='idle'
            until=time.monotonic()+6
        w.resize(width,height)
        w.move(max(area.x,min(round(x),area.x+area.width-width)),
               max(area.y,min(round(y),area.y+area.height-height)))
        shape()
        try:
            size_file.parent.mkdir(parents=True,exist_ok=True)
            with tempfile.NamedTemporaryFile('w',dir=size_file.parent,delete=False) as f:
                f.write(str(size))
            os.replace(f.name,size_file)
        except OSError as err:
            print('Could not save Labubu size',err,file=sys.stderr)
        return True
    def press(_,e):
        nonlocal origin,dragging,pose
        if e.button==1:
            origin=(e.x_root,e.y_root,*w.get_position())
            dragging=False
            sequence.clear()
            pose='idle'
            shape()
        if e.button==3: w.destroy()
    def motion(_,e):
        nonlocal dragging,panel_shift
        if origin is None: return
        x,y,left,top=origin
        dx,dy=e.x_root-x,e.y_root-y
        if dragging or math.hypot(dx,dy)>6:
            panel_shift=0
            dragging=True
            w.move(round(left+dx),round(top+dy))
    def release(_,e):
        nonlocal origin,expanded,until,height,panel_shift,view
        if e.button!=1 or origin is None: return
        origin=None
        until=time.monotonic()+15
        if not dragging and expanded and (view=='models' or on_antigravity(e.x/zoom,e.y/zoom)):
            view='limits' if view=='models' else 'models'
            if view=='models': refresh_soon()
            w.queue_draw()
            return
        view='limits'
        if not dragging:
            expanded=not expanded
            x,y=w.get_position()
            height=round((348 if expanded else 208)*zoom)
            if expanded:
                area=w.get_display().get_monitor_at_window(w.get_window()).get_workarea()
                panel_shift=max(0,y+height-area.y-area.height)
                y-=panel_shift
                refresh_soon()
                update_hardware()
            else:
                y+=panel_shift
                panel_shift=0
            w.resize(width,height)
            w.move(x,y)
            shape()
    def tip(_,x,y,k,tooltip):
        if not expanded: return False
        lines=['Last reported limits · resets']
        for name,row in zip(('Codex','Claude','Antigravity'),rows):
            for period,p in zip(('5h','7d'),row):
                if remaining(p)!='—': lines.append(name+' '+period+'  '+datetime.fromtimestamp(p[1]).strftime('%a %d %b %H:%M'))
        tooltip.set_text('\n'.join(lines+[f'Scroll to resize ({size*10}%)','Drag to move · Right-click to close']))
        return True
    w.set_has_tooltip(True); w.connect('query-tooltip',tip)
    w.add_events(Gdk.EventMask.BUTTON_PRESS_MASK | Gdk.EventMask.BUTTON_RELEASE_MASK | Gdk.EventMask.BUTTON1_MOTION_MASK)
    w.add_events(Gdk.EventMask.SCROLL_MASK | Gdk.EventMask.SMOOTH_SCROLL_MASK)
    w.connect('scroll-event',scroll)
    w.connect('button-press-event',press)
    w.connect('motion-notify-event',motion)
    w.connect('button-release-event',release)
    def paint(widget,c):
        c.scale(zoom,zoom)
        draw(widget,c,expanded=expanded,pose=pose,distance=distance,stride=stride,angry=angry,view=view,
             transition=sequence[0][1] if sequence else None)
    w.connect('destroy',Gtk.main_quit)
    w.connect('draw',paint)
    w.show_all(); shape()
    GLib.timeout_add(2000,update_hardware)
    check_ram(); GLib.timeout_add(2000,check_ram)
    GLib.timeout_add_seconds(30,lambda: not expanded or refresh_soon())
    w.add_tick_callback(lambda widget,clock: tick(clock.get_frame_time()/1_000_000))
    Gtk.main()

if __name__=='__main__': start()
