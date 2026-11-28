from __future__ import annotations
import argparse, json, os, re, shutil, subprocess, time, urllib.request
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageEnhance, ImageFilter

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "worker"))
OUT = ROOT / "output" / "local"
SCENES = OUT / "scenes"
OLLAMA_URL = os.environ.get("OLLAMA_URL", "http://127.0.0.1:11434")
OLLAMA_MODEL = os.environ.get("OLLAMA_MODEL", "qwen2.5:7b")
PIPER_MODEL = os.environ.get("PIPER_MODEL", "")
PIPER_CONFIG = os.environ.get("PIPER_CONFIG", "")
WIDTH, HEIGHT, FPS = 1920, 1080, 30
STYLES = {
 "industrial": "Photorealistic industrial atmosphere, engineering-safe, never invent wiring, terminals, parameters, ratings or safety procedures.",
 "cinematic": "Cinematic visual storytelling, dramatic plausible lighting, varied shot scale and camera movement, strong visual progression.",
 "educational": "Clear visual teaching, one concept per scene, simple diagrams and concise readable labels.",
 "documentary": "Evidence-led documentary pacing, neutral tone, distinguish verified facts from interpretation.",
 "social": "Fast hook, concise narration, strong scene changes, vertical-first framing.",
 "custom": "Follow the production brief while preserving factual accuracy and visual continuity."
}
def ollama(messages):
    body=json.dumps({"model":OLLAMA_MODEL,"messages":messages,"stream":False,"options":{"temperature":0.35}}).encode()
    req=urllib.request.Request(OLLAMA_URL.rstrip("/")+"/api/chat",data=body,headers={"Content-Type":"application/json"})
    try:
        with urllib.request.urlopen(req,timeout=600) as response: return json.loads(response.read().decode())["message"]["content"]
    except Exception as exc:
        raise RuntimeError("Local Ollama unavailable. Install Ollama, pull qwen2.5:7b, start it, then retry. "+str(exc))
def parse_json(raw):
    raw=raw.strip()
    fence=chr(96)*3
    if raw.startswith(fence): raw=raw.split("\n",1)[-1].rsplit(fence,1)[0].strip()
    a,b=raw.find("{"),raw.rfind("}")
    if a<0 or b<=a: raise ValueError("Agent did not return valid JSON.")
    return json.loads(raw[a:b+1])
def run_agent(role,system,context):
    print("[AGENT]",role)
    return ollama([{"role":"system","content":system},{"role":"user","content":json.dumps(context,ensure_ascii=False)}])
def build_agents(topic,style,language,duration,brief):
    context={"topic":topic,"style":style,"style_guide":STYLES[style],"language":language,"duration_seconds":duration,"brief":brief}
    research=run_agent("Research","Research the topic cautiously. Return key claims, uncertainty flags and suggested reputable source URLs. Never fabricate URLs or exact technical specifications. If you cannot verify something, mark it for verification.",context)
    script_raw=run_agent("Script","Use the research brief. Return ONLY JSON with keys title, hook, narration, scenes. scenes must contain 6-12 objects with title, visual, narration_segment, on_screen_text. Natural narration in requested language, sized for requested duration. Each narration_segment must be copied verbatim from narration. No invented technical values.",{**context,"research":research})
    script=parse_json(script_raw)
    if not script.get("narration") or not isinstance(script.get("scenes"),list) or len(script["scenes"])<4:
        raise ValueError("Script validation failed: narration and at least four scenes are required.")
    direction_raw=run_agent("Director","Return ONLY JSON with visual_bible, continuity_rules, scene_notes. Provide camera, composition and movement notes for each scene. Do not change factual meaning or add technical claims.",{**context,"script":script})
    direction=parse_json(direction_raw)
    return {"topic":topic,"style":style,"language":language,"duration_target":duration,"research":research,"script":script,"direction":direction,"created_at":time.strftime("%Y-%m-%dT%H:%M:%S")}
def font(size,bold=False):
    candidates=["C:/Windows/Fonts/arialbd.ttf" if bold else "C:/Windows/Fonts/arial.ttf","C:/Windows/Fonts/segoeuib.ttf" if bold else "C:/Windows/Fonts/segoeui.ttf","/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"]
    for p in candidates:
        if Path(p).exists(): return ImageFont.truetype(p,size)
    return ImageFont.load_default()
def render_card(index,scene,topic,style,photo,count):
    if photo and Path(photo).exists():
        im=Image.open(photo).convert("RGB"); scale=max(WIDTH/im.width,HEIGHT/im.height)
        im=im.resize((int(im.width*scale),int(im.height*scale)),Image.Resampling.LANCZOS)
        x,y=(im.width-WIDTH)//2,(im.height-HEIGHT)//2
        im=im.crop((x,y,x+WIDTH,y+HEIGHT))
        im=ImageEnhance.Brightness(im).enhance(0.38).filter(ImageFilter.GaussianBlur(1.0))
    else: im=Image.new("RGB",(WIDTH,HEIGHT),(7,17,29))
    d=ImageDraw.Draw(im,"RGBA")
    for x in range(0,WIDTH,80): d.line((x,0,x,HEIGHT),fill=(55,130,175,24),width=1)
    for y in range(0,HEIGHT,80): d.line((0,y,WIDTH,y),fill=(55,130,175,24),width=1)
    d.rectangle((0,0,WIDTH,HEIGHT),fill=(3,10,19,145))
    d.rounded_rectangle((105,90,1815,990),radius=34,outline=(65,170,220,170),width=3)
    d.text((150,145),"SHARIF AUTOMATION / "+style.upper(),font=font(28,True),fill=(112,204,255,255))
    d.text((150,230),f"{index:02d} / {count:02d}",font=font(25),fill=(150,180,205,255))
    d.text((150,340),str(scene.get("title",topic))[:100],font=font(62,True),fill=(245,249,255,255))
    d.text((150,470),str(scene.get("visual",""))[:380],font=font(30),fill=(188,210,230,255))
    d.rounded_rectangle((150,800,1750,900),radius=18,fill=(10,38,58,220),outline=(54,150,195,180),width=2)
    d.text((185,830),str(scene.get("on_screen_text",""))[:140],font=font(28,True),fill=(225,243,255,255))
    d.text((150,930),topic[:120],font=font(20),fill=(135,165,190,255))
    path=SCENES/f"scene_{index:02d}.png"; im.save(path); return path
def run_cmd(cmd): subprocess.run([str(x) for x in cmd],check=True)
def render(job):
    if not shutil.which("ffmpeg") or not shutil.which("ffprobe"): raise RuntimeError("FFmpeg and FFprobe must be installed and available in PATH.")
    if not shutil.which("piper"): raise RuntimeError("Piper is missing. Install local/requirements.txt.")
    if not PIPER_MODEL: raise RuntimeError("Set PIPER_MODEL to a downloaded local Piper .onnx voice.")
    OUT.mkdir(parents=True,exist_ok=True); SCENES.mkdir(parents=True,exist_ok=True)
    (OUT/"job.json").write_text(json.dumps(job,ensure_ascii=False,indent=2),encoding="utf-8")
    narration=OUT/"narration.txt"; narration.write_text(job["script"]["narration"],encoding="utf-8")
    audio=OUT/"narration.wav"; cmd=["piper","--model",PIPER_MODEL,"--input_file",str(narration),"--output_file",str(audio)]
    if PIPER_CONFIG: cmd += ["--config",PIPER_CONFIG]
    run_cmd(cmd); photos=[]
    try:
        from assets import fetch_commons_images
        photos=fetch_commons_images(job["topic"],SCENES,limit=min(6,len(job["script"]["scenes"])))
    except Exception as exc: print("[ASSET] Commons unavailable; graphics-only fallback:",exc)
    cards=[]
    for i,scene in enumerate(job["script"]["scenes"],1):
        photo=photos[(i-1)%len(photos)] if photos else None
        cards.append(render_card(i,scene,job["topic"],job["style"],photo,len(job["script"]["scenes"])))
    audio_duration=float(subprocess.check_output(["ffprobe","-v","error","-show_entries","format=duration","-of","default=noprint_wrappers=1:nokey=1",str(audio)],text=True).strip())
    per_scene=audio_duration/len(cards); clips=[]
    for i,card in enumerate(cards,1):
        clip=OUT/f"clip_{i:02d}.mp4"; frames=max(1,round(per_scene*FPS))
        run_cmd(["ffmpeg","-y","-loop","1","-i",card,"-vf",f"scale={WIDTH}:{HEIGHT},zoompan=z='min(zoom+0.00035,1.07)':d={frames}:s={WIDTH}x{HEIGHT}:fps={FPS},format=yuv420p","-t",f"{per_scene:.3f}","-an","-c:v","libx264","-preset","veryfast","-crf","21",clip])
        clips.append(clip)
    concat=OUT/"concat.txt"; concat.write_text("".join(f"file '{p.as_posix()}'\n" for p in clips),encoding="utf-8")
    silent=OUT/"silent.mp4"; run_cmd(["ffmpeg","-y","-f","concat","-safe","0","-i",concat,"-c","copy",silent])
    final=OUT/"final.mp4"
    run_cmd(["ffmpeg","-y","-i",silent,"-i",audio,"-map","0:v:0","-map","1:a:0","-c:v","copy","-c:a","aac","-b:a","160k","-shortest","-movflags","+faststart",final])
    report=subprocess.check_output(["ffprobe","-v","error","-show_entries","format=duration:stream=codec_name,width,height,r_frame_rate","-of","json",final],text=True)
    (OUT/"render_report.json").write_text(report,encoding="utf-8")
    print("[DELIVERED]",final.resolve()); print("[QA]",report)
def main():
    p=argparse.ArgumentParser(); p.add_argument("--topic",required=True); p.add_argument("--style",choices=STYLES,default="industrial")
    p.add_argument("--language",default="English"); p.add_argument("--duration",type=int,default=180); p.add_argument("--brief",default="")
    a=p.parse_args()
    if not 20<=a.duration<=900: raise SystemExit("duration must be 20-900 seconds")
    job=build_agents(a.topic,a.style,a.language,a.duration,a.brief); OUT.mkdir(parents=True,exist_ok=True)
    (OUT/"job.json").write_text(json.dumps(job,ensure_ascii=False,indent=2),encoding="utf-8")
    print("[RESEARCH]",job["research"][:1000]); print("[SCRIPT]",job["script"]["title"])
    print("[DIRECTOR]",job["direction"].get("visual_bible","")); render(job)
if __name__=="__main__": main()
