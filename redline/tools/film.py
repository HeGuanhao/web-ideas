"""Render a silent twenty-second cut of REDLINE using the local browser GPU.
Open the printed loopback URL, then press the render button. FFmpeg reads high-quality
JPEG frames from a pipe. If the renderer stops, reopen the URL to resume. The regular website and wallpaper use no server.
"""
import argparse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import re
import runpy
import shutil
import subprocess
import sys
import threading
import time

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
WORK = ROOT / 'blender/scratch'
SECONDS = 20


def encoder():
    exe = shutil.which('ffmpeg')
    if exe:
        return exe
    sys.path.insert(0, str(WORK / 'encoding'))
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except ImportError:
        sys.exit('Add FFmpeg to PATH or run python -m pip install --target blender/scratch/encoding imageio-ffmpeg==0.6.0')


def page(args):
    pack = runpy.run_path(str(HERE / 'pack-web.py'))
    def tag(m):
        name = m.group(1)
        if name == 'src/main.js':
            source = (ROOT / name).read_text('utf-8')
            # Supply an offline, deterministic frame clock instead of the UI
            # loop. Leave all scene updates, camera math and effects intact.
            source = source[:source.index('    return {draw,resize,select,')]
            source = source.replace("matchMedia('(prefers-reduced-motion: reduce)')", "{matches:false}")
            source = source.replace('set.title.visible=whole&&!desktop', 'set.title.visible=whole&&!detail&&!desktop')
            config = json.dumps(dict(width=args.width, height=args.width*9//16, hz=args.fps,
                                     seconds=SECONDS, samples=args.samples))
            source += """
    return {renderer,cam,set,objects,develop,select,draw};
  }
  const btn=document.getElementById('render');
  const config="""+config+""";
  const post=async (n,pixels)=>{
    const req=await fetch('/film/'+n,{method:'POST',body:pixels,
      headers:{'Content-Type':'application/octet-stream'}});
    if(!req.ok)throw new Error('Frame '+n+': HTTP '+req.status);
  };
  function wake(){}
  function reportFrames(n,total){btn.textContent=n===total?'已完成 · '+n+' 帧':'输出中   '+n+' / '+total}
  btn.onclick=async ()=>{
    btn.disabled=true;
    btn.textContent='载入车手与摄影棚';
    try{
      const main=await setup();
      function expose(v){
        lens=v.lens;detail=v.detail;angle=v.yaw;pitch=v.pitch;zoom=v.zoom;
        mouseX=dx=v.x;mouseY=dy=v.y;
        main.develop.exposure.value=v.opacity;
      }
      await RedlineScore({...config,main,expose,first:__FILM_START__,send:post,progress:reportFrames});
    }catch(e){btn.textContent='中断  '+e.message;console.error(e)}
  };
})();
"""
            return '<script>'+ (HERE / 'film.js').read_text('utf-8') + source +'</script>'
        if name == 'src/develop.js':
            s = (ROOT / name).read_text('utf-8')
            return '<script>'+s.replace('return {resize,frame,point,photo};',
                                        'return {resize,frame,point,photo,exposure:u.opacity};')+'</script>'
        return pack['script'](m, True)
    html = (ROOT / 'index.html').read_text('utf-8')
    html = html.replace('<link rel="stylesheet" href="src/style.css">', """<style>
      body{background:#0b0506;color:#fff;margin:0;display:grid;place-items:center;height:100vh}
      #editorial > :not(canvas),#loading,#fail,#notice{display:none!important}
      #editorial{display:grid;place-items:center} canvas{width:min(100vw,177.77778vh);height:auto;display:block;position:absolute;pointer-events:none}
      #render{position:fixed;bottom:18px;background:#9e0c16;color:#fff;z-index:99;border:0;
        font:600 15px system-ui;letter-spacing:.09em;border-radius:4px;padding:13px 24px}
    </style>""")
    html = html.replace('<script src=', '<button id="render">渲染短片</button><script src=', 1)
    html = re.sub(r'<script src="(.*?)"></script>', tag, html)
    return html.encode('utf-8')


def run(args):
    if args.width % 32 or not 640 <= args.width <= 3840:
        sys.exit('Use a multiple of 32 between 640 and 3840 for --width.')
    WORK.mkdir(exist_ok=True, parents=True)
    target = args.output.resolve()
    if target.suffix.lower() != '.mp4':
        sys.exit('Use an .mp4 output file.')
    target.parent.mkdir(exist_ok=True, parents=True)
    pending = target.with_suffix('.part.mp4')
    host = '127.0.0.1'
    address = f'{host}:{args.port}'
    w, h = args.width, args.width * 9 // 16
    outw = min(1920, w)
    total = SECONDS * args.fps
    cmd = [encoder(), '-hide_banner', '-loglevel', 'error', '-nostdin', '-y',
           '-f','image2pipe','-framerate',str(args.fps),'-vcodec','mjpeg','-i','pipe:0',
           '-an', '-vf',f'scale={outw}:-2:flags=lanczos+accurate_rnd:in_range=full:out_range=tv:in_color_matrix=bt601:out_color_matrix=bt709,format=yuv420p',
           '-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709',
           '-c:v','libx264','-crf','14','-preset','medium','-movflags','+faststart',
           '-metadata','title=REDLINE',str(pending)]
    template = page(args)
    lock = threading.Lock()
    class Reel(BaseHTTPRequestHandler):
        def log_message(self, fmt, *values):
            pass

        def do_GET(self):
            if self.path != '/' or self.headers.get('Host') != address:
                return self.send_error(404)
            copy = template.replace(b'__FILM_START__',str(server.index).encode())
            self.send_response(200)
            self.send_header('Content-Type','text/html; charset=utf-8')
            self.send_header('Cache-Control','no-store')
            self.send_header('Content-Length',str(len(copy)))
            self.send_header('X-Frame-Options','DENY')
            print(f'Starting at {server.index}/{total}',flush=True)
            self.end_headers()
            self.wfile.write(copy)

        def do_POST(self):
            if (self.headers.get('Host') != address or self.headers.get('Origin') != 'http://'+address
                    or self.headers.get('Content-Type') != 'application/octet-stream'
                    or not self.headers.get('Content-Length','').isdigit()):
                return self.send_error(400)
            with lock:
                if self.path != f'/film/{server.index}' or server.index >= total:
                    return self.send_error(409)
                n = int(self.headers['Content-Length'])
                if not 1024 <= n <= w*h*4:
                    return self.send_error(400)
                data = self.rfile.read(n)
                if len(data) != n or data[:2] != b'\xff\xd8' or data[-2:] != b'\xff\xd9':
                    return self.send_error(400)
                if server.index == 0:
                    server.start = time.monotonic()
                    server.proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
                proc = server.proc
                proc.stdin.write(data)
                server.index += 1
                if server.index == total:
                    proc.stdin.close()
                    if proc.wait() != 0:
                        return self.send_error(500)
                    pending.replace(target)
                if server.index == 1 or server.index % args.fps == 0:
                    report = f'{server.index}/{total}   {time.monotonic()-server.start:.2f} s   {n} bytes'
                    (WORK/'film-progress.log').write_text(report,'ascii')
                    print(report,flush=True)
                self.send_response(204)
                self.end_headers()
                if server.index == total:
                    print('Wrote',target,flush=True)
                    server.shutdown()

    with ThreadingHTTPServer((host,args.port), Reel) as server:
        server.index = 0
        server.proc = None
        print('Open http://'+address+'/', flush=True)
        try:
            server.serve_forever()
        finally:
            if server.proc and server.proc.poll() is None:
                server.proc.stdin.close()
                server.proc.wait()


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--port', default=8776, type=int)
    parser.add_argument('--width', default=2560, type=int)
    parser.add_argument('--fps', default=60, choices=(2,24,30,48,60), type=int)
    parser.add_argument('--samples', default=3, choices=(1,2,3,4), type=int)
    parser.add_argument('--output', default=WORK/'REDLINE-Motion.mp4', type=Path)
    run(parser.parse_args())
