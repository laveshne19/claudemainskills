"""UGC style clip: full-screen presenter clips, plain white captions with black outline, voice + soft music.
usage: ugc_sample.py spec.json out.mp4
spec: {"voice": "af_heart", "music_style": 7, "scenes": [{"clip": mp4 or still png/jpg, "t": seconds or null, "say": "voice line", "cap": "caption\\nsecond line"}]}"""
import sys, os, json, subprocess, tempfile
from PIL import Image, ImageDraw, ImageFont
spec = json.load(open(sys.argv[1])); out = sys.argv[2]
base = os.path.dirname(os.path.abspath(sys.argv[1])); tmp = tempfile.mkdtemp(dir=base)
TTS = '/tmp/claude-0/s/958839151456/scratchpad/tts'
F = ImageFont.truetype('/usr/share/fonts/opentype/inter/Inter-Bold.otf', 68)
def run(*a): subprocess.run(a, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
def dur(p): return float(subprocess.check_output(['ffprobe','-v','error','-show_entries','format=duration','-of','csv=p=0',p]))
parts = []
for i, s in enumerate(spec['scenes']):
    wav = f'{tmp}/v{i}.wav'
    subprocess.run(['python3', 'say.py', spec.get('voice', 'af_heart'), 'en-us', '1.04', wav, s['say']], cwd=TTS, check=True, stdout=subprocess.DEVNULL)
    need = dur(wav) + 0.35
    cap = Image.new('RGBA', (1080, 1920), (0, 0, 0, 0)); d = ImageDraw.Draw(cap)
    lines = s['cap'].split('\n'); y = s.get('cap_y', 1400)
    for ln in lines:
        f = F; z = 68
        while d.textlength(ln, font=f) > 760 and z > 36: z -= 2; f = ImageFont.truetype('/usr/share/fonts/opentype/inter/Inter-Bold.otf', z)
        d.text((540, y), ln, font=f, fill=(255, 255, 255), anchor='mm', stroke_width=7, stroke_fill=(0, 0, 0)); y += 88
    cap.save(f'{tmp}/c{i}.png')
    src = os.path.join(base, s['clip']); seg = f'{tmp}/s{i}.mp4'
    if src.lower().endswith(('.png', '.jpg')):
        vf = f"scale=1188:2112:flags=lanczos,zoompan=z='1+0.06*on/({need}*30)':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={int(need*30)+1}:s=1080x1920:fps=30"
        inp = ['-loop', '1', '-t', '1', '-i', src]
    else:
        use = s.get('t') or dur(src); k = need / use
        vf = f"trim=0:{use},setpts={k}*PTS,minterpolate=fps=30:mi_mode=blend,scale=1080:1920:flags=lanczos:force_original_aspect_ratio=increase,crop=1080:1920,unsharp=5:5:0.6"
        inp = ['-i', src]
    run('ffmpeg', '-v', 'error', '-y', *inp, '-i', f'{tmp}/c{i}.png', '-i', wav, '-filter_complex',
        f"[0:v]{vf}[v];[v][1:v]overlay=0:0[o];[2:a]apad[a]", '-map', '[o]', '-map', '[a]', '-t', f'{need}', '-r', '30',
        '-c:v', 'libx264', '-crf', '17', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-ar', '44100', '-ac', '2', seg)
    parts.append(seg)
open(f'{tmp}/l.txt', 'w').write(''.join(f"file '{p}'\n" for p in parts))
run('ffmpeg', '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', f'{tmp}/l.txt', '-c:v', 'libx264', '-crf', '18', '-pix_fmt', 'yuv420p',
    '-c:a', 'aac', '-b:a', '160k', '-movflags', '+faststart', out)
print(out, round(dur(out), 1))
