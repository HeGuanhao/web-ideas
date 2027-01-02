"""Build a portable x64 WebView2 wallpaper with the system C# compiler.
Only the first build needs to download the pinned Microsoft SDK from NuGet.
"""
from pathlib import Path
import os,sys,zipfile,urllib.request,subprocess,shutil,hashlib
HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
WORK=ROOT/'blender/scratch/wv2'
VERSION='1.0.4402.50'
SDK='https://api.nuget.org/v3-flatcontainer/microsoft.web.webview2/{0}/microsoft.web.webview2.{0}.nupkg'.format(VERSION)
DIGEST='ce932a5fc2e49a050839434eec3d31f8ff0b7cb8e2ffcc79cb541b256f4b1f2b'
CORE='Microsoft.Web.WebView2.Core.dll'
FORMS='Microsoft.Web.WebView2.WinForms.dll'
CSC=Path(os.environ['SystemRoot'])/'Microsoft.NET/Framework64/v4.0.30319/csc.exe'

B2='--b2' in sys.argv

def build(dst):
    dst.mkdir(parents=True,exist_ok=True)
    WORK.mkdir(parents=True,exist_ok=True)
    abi=WORK/'sdk.zip'
    if not abi.is_file():urllib.request.urlretrieve(SDK,abi)
    if hashlib.sha256(abi.read_bytes()).hexdigest()!=DIGEST:raise RuntimeError('WebView2 SDK hash mismatch')
    with zipfile.ZipFile(abi) as package:
        for src,dest in [('lib/net462/'+s,s) for s in [CORE,FORMS]]+[
             ('runtimes/win-x64/native/WebView2Loader.dll','WebView2Loader.dll'),
             ('NOTICE.txt','WebView2-NOTICE.txt'),('LICENSE.txt','WebView2-LICENSE.txt')]:
            (dst/dest).write_bytes(package.read(src))
    subprocess.run([sys.executable,HERE/'emblem.py',WORK/'mark.ico'],check=True)
    common=[str(CSC),'/nologo','/codepage:65001','/optimize+','/platform:x64',
            '/win32icon:'+str(WORK/'mark.ico'),'/win32manifest:'+str(HERE/'app.manifest'),
            '/reference:System.Windows.Forms.dll','/reference:System.Drawing.dll',
            '/reference:'+str(dst/CORE),'/reference:'+str(dst/FORMS)]
    if B2:common.append('/define:B2')
    files=[HERE/'ShellSurface.cs',HERE/'Photograph.cs',HERE/'Backdrop.cs']
    for name,opts in [('REDLINE',['/target:winexe']),('Preview',['/target:winexe','/define:PREVIEW'])]:
        subprocess.run(common+opts+['/out:'+str(dst/(name+'.exe'))]+files,check=True)
    # The check build is removed from the deliverable. No desktop parenting is
    # attempted here. Only a private pair of invisible test windows is used.
    check=WORK/'check'
    check.mkdir(exist_ok=True)
    for name in [CORE,FORMS,'WebView2Loader.dll']:shutil.copy2(dst/name,check/name)
    exe=check/'ShellCheck.exe'
    subprocess.run(common+['/target:exe','/out:'+str(exe)]+files,check=True)
    subprocess.run([exe,'--check'],check=True)
    if B2:
        subprocess.run(['node',ROOT/'blender/realtime/scroll/build.cjs','--wallpaper'],
                       env={**os.environ,'OUTPUT':str(dst)},check=True)
    else:
        subprocess.run([sys.executable,ROOT/'tools/pack-web.py',dst/'Wallpaper.html','--wallpaper'],check=True)
    if '--test' in sys.argv:
        probe=check/'WindowSmoke.exe'
        shutil.copy2(dst/'Wallpaper.html',check/'Wallpaper.html')
        subprocess.run(common+['/target:exe','/define:SMOKETEST','/out:'+str(probe)]+files,check=True)
        pictures=[str(Path(q).resolve()) for q in sys.argv[2:] if q.lower().endswith('.png')]
        subprocess.run([probe,*pictures],timeout=50,check=True)
    guide=HERE/('guide-b2.txt' if B2 else 'guide.txt')
    (dst/'使用说明.txt').write_text(guide.read_text('utf-8'),encoding='utf-8-sig')
    if B2:
        # Allowlist release files so an older thumbnail folder, profile or test
        # binary cannot be unintentionally published with the desktop package.
        with zipfile.ZipFile(dst.parent/'REDLINE-Wallpaper.zip','w',zipfile.ZIP_DEFLATED,compresslevel=5) as archive:
            for part in ['Preview.exe','REDLINE.exe',CORE,FORMS,'WebView2Loader.dll',
                         'WebView2-LICENSE.txt','WebView2-NOTICE.txt','Wallpaper.html','使用说明.txt']:
                archive.write(dst/part,'REDLINE-Wallpaper/'+part)
    print('Built',dst)

if __name__=='__main__':build(Path(sys.argv[1]).resolve() if len(sys.argv)>1 else ROOT/'dist/REDLINE-Wallpaper')
