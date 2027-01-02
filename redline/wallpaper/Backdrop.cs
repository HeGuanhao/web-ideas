// One local WebView2 and a notification-area menu. No installer, service,
// startup task, global hooks, key capture, or network server.
using System;
using System.Diagnostics;
using System.Drawing;
using System.Globalization;
using System.IO;
using System.Threading;
using System.Windows.Forms;
using Microsoft.Web.WebView2.Core;
using Microsoft.Web.WebView2.WinForms;
using Microsoft.Win32;

namespace Redline {
    internal static class Program {
        [STAThread] static int Main(string[] args) {
            ShellSurface.SetDpi();
            Application.EnableVisualStyles();
            Application.SetCompatibleTextRenderingDefault(false);
            if(Array.IndexOf(args,"--check")>=0) {
                try {
                    bool ok=ShellSurface.LocalCheck();
                    var system=ShellSurface.Find(false);
                    var version=CoreWebView2Environment.GetAvailableBrowserVersionString();
                    Console.WriteLine("Local child window: "+ok+" / WebView2 "+version+
                        " / existing shell surface: "+(system==null?"not prepared":system.Layered?"layered":"classic"));
                    return ok && !String.IsNullOrEmpty(version) ? 0 : 2;
                }catch(Exception ex){Console.WriteLine(ex);return 3;}
            }
            bool preview=Array.IndexOf(args,"--preview")>=0;
#if SMOKETEST
            preview=true;
            Console.WriteLine("Probe: independent local window");
            using(var watchdog=new System.Threading.Timer(delegate(object state){
                Console.WriteLine("Probe timeout");Environment.Exit(9);
            },null,45000,System.Threading.Timeout.Infinite)) {
#endif
#if PREVIEW
            preview=true;
#endif
            bool acquired;
#if SMOKETEST
            var key=@"Local\Redline.Probe."+Process.GetCurrentProcess().Id;
#else
            const string key=@"Local\Redline.Slipstream.Desktop";
#endif
            using(var mutex=new Mutex(true,key,out acquired)) {
                if(!acquired) {
                    MessageBox.Show("REDLINE 已在运行。请在任务栏的通知区域右键单击红色图标。","REDLINE",MessageBoxButtons.OK,MessageBoxIcon.Information);
                    return 0;
                }
                try {
                    var file=Path.Combine(AppDomain.CurrentDomain.BaseDirectory,"Wallpaper.html");
                    if(!File.Exists(file))throw new FileNotFoundException("请先把整个压缩包解压，再从同一目录启动程序。","Wallpaper.html");
                    using(var app=new Controller(file,preview)) {
#if !B2
                        foreach(string arg in args)if(arg.EndsWith(".png",StringComparison.OrdinalIgnoreCase)){
                            app.LoadTake(arg);
                            break;
                        }
#endif
                        Application.Run(app);
                    }
                }catch(Exception ex){
                    MessageBox.Show(ex.Message,"REDLINE",MessageBoxButtons.OK,MessageBoxIcon.Error);
                    return 1;
                }finally{mutex.ReleaseMutex();}
            }
#if SMOKETEST
            }
#endif
            return 0;
        }
    }

#if SMOKETEST
    // The fixture never attaches to Explorer or changes any desktop setting.
    internal sealed class ProbeSurface : Form {
        internal ProbeSurface() {
            Text="REDLINE  /  integration test";
            StartPosition=FormStartPosition.CenterScreen;
            ShowInTaskbar=false;
            ClientSize=new Size(544,320);
            Opacity=.02;
        }
        protected override bool ShowWithoutActivation { get{return true;} }
    }
#endif

    internal sealed class Controller : ApplicationContext {
        internal readonly string LocalFile;
        internal readonly Icon Art;
        internal string Display=Screen.PrimaryScreen.DeviceName;
        internal int Lens=1,Profile=1,Layout=0;
        internal bool Asleep,Locked;
        internal double Amount=0.82;
        internal string Take="";
        string recent="";
        internal bool Stop,AutoRest=true;
        bool closing,switching,preview;
        readonly NotifyIcon badge;
        readonly ContextMenuStrip tray;
        Backdrop view;

        internal Controller(string file,bool showWindow) {
            LocalFile=file;
#if !SMOKETEST
            Preferences.Load(this);
            recent=Take;
#endif
            Art=Icon.ExtractAssociatedIcon(Application.ExecutablePath);
            tray=new ContextMenuStrip();
            tray.ShowImageMargin=true;
            tray.Opening+=delegate(object sender,System.ComponentModel.CancelEventArgs e) {
                RebuildMenu();e.Cancel=tray.Items.Count==0;
            };
            badge=new NotifyIcon { Text="REDLINE  /  右键管理壁纸",Icon=Art,ContextMenuStrip=tray };
#if !SMOKETEST
            badge.Visible=true;
#endif
            badge.DoubleClick+=delegate{Pause();};
            SystemEvents.DisplaySettingsChanged+=DisplayChange;
            SystemEvents.SessionEnding+=SessionEnd;
            SystemEvents.PowerModeChanged+=PowerChange;
            SystemEvents.SessionSwitch+=LockChange;
            Switch(showWindow);
            RebuildMenu();
#if SMOKETEST
            RebuildMenu();RebuildMenu();
            if(tray.Items.Count<7)throw new InvalidOperationException("No desktop controls");
            Console.WriteLine("Probe: repeated context menu creation OK");
            Lens=9;Layout=1;Profile=0;Amount=.48;AutoRest=false;
            Take="1 0.9277260 0.1070689 -0.0594030 5.9853563 3.0064605 1.7777778 0.0180000 -0.0017459 0.8146069 -0.6877106 0.5120000";
            Preferences.Store(this);
            Lens=1;Layout=0;Profile=1;Amount=.82;AutoRest=true;Take="";
            Preferences.Load(this);
            if(Lens!=9||Layout!=1||Profile!=0||Amount!=.48||AutoRest||!Photograph.Valid(Take))
                throw new InvalidOperationException("Could not recall view");
            Preferences.Clear();
            Lens=1;Layout=0;Profile=1;Amount=.82;AutoRest=true;
#if B2
            Take="";
            Console.WriteLine("Probe: recalled settings");
#else
            Console.WriteLine("Probe: recalled custom camera and settings");
#endif
#endif
        }
        internal Rectangle Area {
            get {
#if SMOKETEST
                if(fixture!=null)return fixture.RectangleToScreen(fixture.ClientRectangle);
#endif
                return Monitor.Bounds;
            }
        }
#if SMOKETEST
        ProbeSurface fixture;
        internal void ProbeMount() {
            if(fixture!=null){ExitThread();return;}
            Console.WriteLine("Probe: preparing a process-owned parent, no Explorer changes");
            fixture=new ProbeSurface();fixture.Show();
            AutoRest=false;
            Switch(false);
            if(preview)Error("Fixture parenting failed");
            Quality(0);Place(1);
        }
#endif
        internal Screen Monitor {
            get {foreach(var s in Screen.AllScreens)if(s.DeviceName==Display)return s;return Screen.PrimaryScreen;}
        }
        void Add(string title,bool chosen,Action fn) {
            var b=new ToolStripMenuItem(title){Checked=chosen};
            b.Click+=delegate{fn();};
            tray.Items.Add(b);
        }
        void Sub(ToolStripMenuItem m,string title,bool chosen,Action fn) {
            var b=new ToolStripMenuItem(title){Checked=chosen};
            b.Click+=delegate{fn();};
            m.DropDownItems.Add(b);
        }
        internal void LoadTake(string file) {
            string data=null;
            try { data=Photograph.Load(file); }
            catch(IOException){} catch(UnauthorizedAccessException){} catch(ArgumentException){} catch(NotSupportedException){}
            if(String.IsNullOrEmpty(data)) {
#if SMOKETEST
                throw new InvalidDataException("Failed to import photograph");
#else
                MessageBox.Show("请使用 REDLINE 网页里按 S 保存的原始 PNG。重新压缩或截图会丢失取景参数。",
                                "REDLINE",MessageBoxButtons.OK,MessageBoxIcon.Information);
                return;
#endif
            }
            recent=data;Recall();
#if SMOKETEST
            Console.WriteLine("Probe: verified REDLINE PNG prefix and CRC");
#endif
        }
        void Recall() {
            Take=recent;Lens=1;Layout=0;view.Sync(true);
        }
        // Open WinForms controls after the WebView callback has returned.
        // The desktop never handles mouse clicks or takes keyboard focus.
        internal void PreviewTools(bool openPhoto) {
            Later(delegate {
                if(!preview||closing||!view.Visible)return;
                if(openPhoto)PickTake();
                else if(!tray.Visible)tray.Show(Cursor.Position);
            });
        }
        void PickTake() {
            using(var dialog=new OpenFileDialog()){
                dialog.Title="载入 REDLINE 网页的取景照片";
                dialog.Filter="REDLINE 取景照片 (*.png)|*.png";
                dialog.Multiselect=false;
                dialog.RestoreDirectory=true;
                if(dialog.ShowDialog()==DialogResult.OK)LoadTake(dialog.FileName);
            }
        }
        void Save(bool store) {
            try{
                if(store)Preferences.Store(this);
                else Preferences.Clear();
                badge.ShowBalloonTip(2600,"REDLINE",store?"已保存当前取景与渲染设置。":"下次启动会恢复默认取景与设置。",ToolTipIcon.Info);
            }catch(Exception ex){
                MessageBox.Show("无法保存启动设置。"+ex.Message,"REDLINE",MessageBoxButtons.OK,MessageBoxIcon.Information);
            }
        }
        void RebuildMenu() {
            while(tray.Items.Count>0) {
                var item=tray.Items[0];
                tray.Items.RemoveAt(0);
                item.Dispose();
            }
            var heading=new ToolStripMenuItem(preview?"REDLINE   /   窗口预览":"REDLINE   /   动态壁纸");
            heading.Enabled=false;tray.Items.Add(heading);
            Add(Stop?"继续动态":"暂停动态",false,Pause);
            Add(preview?"放到桌面图标下方":"切换到窗口预览",false,delegate { Switch(!preview); });
            tray.Items.Add(new ToolStripSeparator());
#if !B2
            Add("载入取景照片…",false,PickTake);
#endif
            var lenses=new ToolStripMenuItem("取景");
            if(recent.Length>0)Sub(lenses,"上次载入的照片",Take.Length>0,Recall);
            Sub(lenses,"车手",Take.Length==0&&Lens==1,delegate{Frame(1);});
            Sub(lenses,"眼神特写",Take.Length==0&&Lens==4,delegate{Frame(4);});
            Sub(lenses,"皮手套",Take.Length==0&&Lens==7,delegate{Frame(7);});
#if B2
            Sub(lenses,"手动换挡",Lens==8,delegate{Frame(8);});
#else
            Sub(lenses,"后颈发束",Take.Length==0&&Lens==8,delegate{Frame(8);});
#endif
            lenses.DropDownItems.Add(new ToolStripSeparator());
#if B2
            Sub(lenses,"木质方向盘",Lens==2,delegate{Frame(2);});
#else
            Sub(lenses,"座舱全景",Take.Length==0&&Lens==2,delegate{Frame(2);});
#endif
            Sub(lenses,"踏板与脚舱",Take.Length==0&&Lens==9,delegate{Frame(9);});
            lenses.DropDownItems.Add(new ToolStripSeparator());
            Sub(lenses,"整车",Take.Length==0&&Lens==0,delegate{Frame(0);});
            Sub(lenses,"车尾弧光",Take.Length==0&&Lens==5,delegate{Frame(5);});
#if B2
            Sub(lenses,"转速仪表",Lens==6,delegate{Frame(6);});
#else
            Sub(lenses,"俯视座舱",Take.Length==0&&Lens==6,delegate{Frame(6);});
#endif
            Sub(lenses,"破镜定格",Take.Length==0&&Lens==3,delegate{Frame(3);});
            tray.Items.Add(lenses);
            var compose=new ToolStripMenuItem("构图");
            Sub(compose,"左侧留白",Layout==1,delegate{Place(1);});
            Sub(compose,"原构图",Layout==0,delegate{Place(0);});
            Sub(compose,"右侧留白",Layout==-1,delegate{Place(-1);});
            tray.Items.Add(compose);
            var motion=new ToolStripMenuItem("鼠标跟随");
            Sub(motion,"轻微",Amount==.48,delegate{Intensity(.48);});
            Sub(motion,"自然",Amount==.82,delegate{Intensity(.82);});
            Sub(motion,"明显",Amount==1.19,delegate{Intensity(1.19);});
            Sub(motion,"关闭跟随",Amount==0,delegate{Intensity(0);});
            tray.Items.Add(motion);
            var perf=new ToolStripMenuItem("渲染");
            Sub(perf,"节能   ·   20 帧",Profile==0,delegate{Quality(0);});
            Sub(perf,"均衡   ·   30 帧",Profile==1,delegate{Quality(1);});
            Sub(perf,"高分辨率   ·   30 帧",Profile==2,delegate{Quality(2);});
            tray.Items.Add(perf);
            if(!preview && Screen.AllScreens.Length>1) {
                var monitors=new ToolStripMenuItem("显示器");
                int i=1;
                foreach(var screen in Screen.AllScreens) {
                    string name=screen.DeviceName;
                    string text=(i++)+"  ·  "+screen.Bounds.Width+" × "+screen.Bounds.Height+(screen.Primary?"    主屏":"");
                    Sub(monitors,text,name==Monitor.DeviceName,delegate{Display=name;view.Refit();});
                }
                tray.Items.Add(monitors);
            }
            Add("全屏或最大化时暂停",AutoRest,delegate{AutoRest=!AutoRest;view.Sync(true);});
            tray.Items.Add(new ToolStripSeparator());
            var launch=new ToolStripMenuItem("下次启动");
            Sub(launch,"保存当前取景与设置",false,delegate{Save(true);});
            if(Preferences.Saved)Sub(launch,"清除已保存的设置",false,delegate{Save(false);});
            tray.Items.Add(launch);
            Add("退出并恢复原桌面",false,delegate{ExitThread();});
        }
        internal void Place(int layout) { Layout=layout;view.Sync(true); }
        internal void Frame(int lens) { Take="";Lens=lens;view.Sync(true); }
        internal void Quality(int profile) { Profile=profile;view.Sync(true); }
        internal void Intensity(double value) { Amount=value;view.Sync(true); }
        internal void Pause() { Stop=!Stop;view.Sync(true); }
        internal void Error(string msg) {
            if(closing)return;
#if SMOKETEST
            Console.WriteLine("Probe failed: "+msg);
            Environment.Exit(5);
#else
            MessageBox.Show(msg,"REDLINE",MessageBoxButtons.OK,MessageBoxIcon.Information);
#endif
            ExitThread();
        }
        internal void Disconnected() {
            if(closing||switching)return;
            Switch(true);
            badge.ShowBalloonTip(4200,"REDLINE","桌面图层暂不可用，已切换到窗口预览。",ToolTipIcon.Info);
        }
        void Switch(bool asPreview) {
            if(closing||switching)return;
            switching=true;
            try {
                if(view!=null){view.Close();view.Dispose();}
#if SMOKETEST
                var desktop=asPreview?null:new ShellSurface(fixture.Handle,IntPtr.Zero,false);
#else
                var desktop=asPreview?null:ShellSurface.Find(true);
#endif
                preview=desktop==null;
                view=new Backdrop(this,desktop);
                if(desktop!=null&&!view.DockBehindIcons()) {
                    view.Dispose();
                    preview=true;
                    view=new Backdrop(this,null);
                }
                view.FormClosed+=delegate { if(!switching&&!closing)ExitThread(); };
                view.Show();
                if(!asPreview&&preview)badge.ShowBalloonTip(4600,"REDLINE","未找到合适的桌面背景图层，已打开窗口预览。",ToolTipIcon.Warning);
            }finally{switching=false;}
        }
        void Later(Action action) {
            if(!closing&&view!=null&&view.IsHandleCreated&&!view.IsDisposed) {
                try {view.BeginInvoke(action);}catch(InvalidOperationException){}
            }
        }
        void SessionEnd(object sender,SessionEndingEventArgs e){Later(ExitThread);}
        void DisplayChange(object sender,EventArgs e){Later(delegate{view.Refit();});}
        void LockChange(object sender,SessionSwitchEventArgs e) {
            if(e.Reason==SessionSwitchReason.SessionLock||e.Reason==SessionSwitchReason.SessionUnlock)
                Later(delegate { Locked=e.Reason==SessionSwitchReason.SessionLock;view.Sync(true); });
        }
        void PowerChange(object sender,PowerModeChangedEventArgs e) {
            if(e.Mode==PowerModes.Resume)Later(delegate{Asleep=false;view.Refit();});
            if(e.Mode==PowerModes.Suspend)Later(delegate{Asleep=true;view.Sync(true);});
        }
        protected override void ExitThreadCore() {
            if(closing)return;
            closing=true;
            SystemEvents.DisplaySettingsChanged-=DisplayChange;
            SystemEvents.SessionEnding-=SessionEnd;
            SystemEvents.PowerModeChanged-=PowerChange;
            SystemEvents.SessionSwitch-=LockChange;
            if(view!=null&&!view.IsDisposed){view.Close();view.Dispose();}
#if SMOKETEST
            if(fixture!=null)fixture.Dispose();
#endif
            badge.Visible=false;badge.Dispose();
            tray.Dispose();Art.Dispose();
            base.ExitThreadCore();
        }
    }

    internal sealed class Backdrop : Form {
        readonly Controller app;
        readonly ShellSurface wallpaper;
        readonly System.Windows.Forms.Timer pointer;
        readonly WebView2 web;
        bool ready,wasPaused,covered,broken;
#if SMOKETEST
        int pass;
#endif
        Point previous=Point.Empty;
        int ticks,previousFrame=-1,previousProfile=-1,previousLayout=-2;
        double previousStrength=-1;
        string previousTake;
        internal Backdrop(Controller owner,ShellSurface surface) {
            app=owner;wallpaper=surface;
            AutoScaleMode=AutoScaleMode.None;
#if B2
            Text="REDLINE   /   破镜     ·     单击切换镜头     数字键选镜     右键管理";
#else
            Text="REDLINE   /   动态壁纸预览     ·     单击选取景     右键管理     O 载入原图";
#endif
            BackColor=Color.FromArgb(62,3,10);
            Icon=owner.Art;
            if(surface!=null) {
                ShowInTaskbar=false;FormBorderStyle=FormBorderStyle.None;
                StartPosition=FormStartPosition.Manual;
                Bounds=app.Area;
            }else{
                StartPosition=FormStartPosition.CenterScreen;
                Rectangle r=app.Monitor.WorkingArea;
                int w=Math.Min(1320,Math.Min((int)(r.Width*.76),(int)(r.Height*1.27)));
                ClientSize=new Size(w,w*9/16);MinimumSize=new Size(432,284);
#if SMOKETEST
                ShowInTaskbar=false;
                ClientSize=new Size(576,324);
                Opacity=.02;
#endif
            }
            web=new WebView2 { Dock=DockStyle.Fill,DefaultBackgroundColor=BackColor,AllowExternalDrop=false };
            Controls.Add(web);
            pointer=new System.Windows.Forms.Timer { Interval=23 };
            pointer.Tick+=delegate{Sync(false);};
            Shown+=LoadPage;
            FormClosing+=delegate { ready=false;pointer.Stop(); };
        }
#if SMOKETEST
        protected override bool ShowWithoutActivation { get{return true;} }
#else
        protected override bool ShowWithoutActivation { get{return wallpaper!=null;} }
#endif
        internal bool DockBehindIcons(){return wallpaper!=null && wallpaper.Attach(Handle,app.Area);}
        internal void Refit() {
            if(IsDisposed)return;
            if(wallpaper!=null && !wallpaper.Fit(Handle,app.Area)) {
                app.Disconnected();return;
            }
            web.Bounds=ClientRectangle;
            Sync(true);
        }
        async void LoadPage(object sender, EventArgs e) {
            try {
#if SMOKETEST
                var cache=Path.Combine(AppDomain.CurrentDomain.BaseDirectory,"TestWebView");
#else
                var cache=Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),"Redline","WebView2");
#endif
                var env=await CoreWebView2Environment.CreateAsync(null,cache);
                if(IsDisposed||Disposing)return;
                await web.EnsureCoreWebView2Async(env);
                if(IsDisposed||Disposing)return;
                var core=web.CoreWebView2;
                core.Settings.AreDefaultContextMenusEnabled=false;
                core.Settings.IsStatusBarEnabled=false;
                core.Settings.IsZoomControlEnabled=false;
                core.Settings.IsWebMessageEnabled=true;
                core.Settings.IsBuiltInErrorPageEnabled=false;
                core.Settings.AreDevToolsEnabled=false;
                core.Settings.IsGeneralAutofillEnabled=false;
                core.Settings.IsPasswordAutosaveEnabled=false;
                var source=new Uri(app.LocalFile);
                core.NavigationStarting+=delegate(object s,CoreWebView2NavigationStartingEventArgs ne) {
                    Uri uri;
                    if(!Uri.TryCreate(ne.Uri,UriKind.Absolute,out uri)||!uri.IsFile||
                        !String.Equals(uri.LocalPath,source.LocalPath,StringComparison.OrdinalIgnoreCase))ne.Cancel=true;
                };
                core.NewWindowRequested+=delegate(object s,CoreWebView2NewWindowRequestedEventArgs ne){ne.Handled=true;};
                core.PermissionRequested+=delegate(object s,CoreWebView2PermissionRequestedEventArgs pe){pe.State=CoreWebView2PermissionState.Deny;};
                core.NavigationCompleted+=delegate(object s,CoreWebView2NavigationCompletedEventArgs ne) {
                    if(!ne.IsSuccess&&!IsDisposed&&!Disposing)Report("无法打开本地壁纸文件。请检查 Wallpaper.html 是否与程序在同一目录。");
                };
                core.WebMessageReceived+=Message;
#if SMOKETEST
                Console.WriteLine("Probe: WebView2 ready, local page");
#endif
#if SMOKETEST && B2
                pass=-1;
#endif
                core.Navigate(source.AbsoluteUri+"#wallpaper");
            }catch(Exception ex) {
                if(!IsDisposed&&!Disposing)Report("未能载入动态壁纸。请检查 Microsoft Edge WebView2 Runtime。\r\n"+ex.Message);
            }
        }
        void Report(string msg) {
            if(broken||Disposing||IsDisposed)return;
            broken=true;
            BeginInvoke(new Action(delegate{app.Error(msg);}));
        }
        void Message(object sender,CoreWebView2WebMessageReceivedEventArgs e) {
            if(IsDisposed||Disposing)return;
            string value;
            try {value=e.TryGetWebMessageAsString();}catch(ArgumentException){return;}
            switch(value){
                case "ready":
                    ready=true;previousTake=null;previousFrame=previousProfile=-1;previousStrength=-1;previousLayout=-2;
                    Sync(true);pointer.Start();
#if SMOKETEST
#if B2
                    Console.WriteLine("Probe: rendering B2 with parallax");
#else
                    Console.WriteLine("Probe: rendering imported angle with parallax");
#endif
                    web.CoreWebView2.PostWebMessageAsJson("{\"x\":-0.85,\"y\":0.33,\"verifyFrame\":true}");
#endif
                    break;
#if SMOKETEST
                case "photoDrawn":
                    Console.WriteLine("Probe: imported photo camera was drawn, checking portrait");
                    web.CoreWebView2.PostWebMessageAsJson("{\"frame\":4,\"layout\":-1,\"strength\":0.8,\"x\":0.75,\"y\":-0.32,\"verifyFrame\":true}");
                    break;
                case "drawn":
#if B2
                    if(pass==-1) {
                        pass=0;
                        web.CoreWebView2.PostWebMessageAsJson("{\"frame\":4,\"layout\":-1,\"strength\":0.8,\"x\":0.75,\"y\":-0.32,\"verifyFrame\":true}");
                        return;
                    }
#endif
                    if(pass++==0) {
                        Console.WriteLine("Probe: portrait responded, switching to suspended glass");
                        web.CoreWebView2.PostWebMessageAsJson("{\"frame\":3,\"layout\":1,\"verifyFrame\":true}");
                        return;
                    }
                    if(pass==2) {
                        Console.WriteLine("Probe: holding cut in the economy profile");
                        web.CoreWebView2.PostWebMessageAsJson("{\"frame\":3,\"profile\":0,\"paused\":true,\"verifyFrame\":true}");
                        return;
                    }
                    if(pass==3) {
                        Console.WriteLine("Probe: rebuilding suspended glass at high resolution");
                        web.CoreWebView2.PostWebMessageAsJson("{\"frame\":3,\"profile\":2,\"paused\":true,\"verifyFrame\":true}");
                        return;
                    }
                    if(pass==4) {
                        Console.WriteLine("Probe: resuming with balanced sampling");
                        web.CoreWebView2.PostWebMessageAsJson("{\"frame\":3,\"profile\":1,\"paused\":false,\"verifyFrame\":true}");
                        return;
                    }
                    if(pass==5) {
                        Console.WriteLine("Probe: glass responded, viewing rear lights");
                        web.CoreWebView2.PostWebMessageAsJson("{\"frame\":5,\"layout\":0,\"verifyFrame\":true}");
                        return;
                    }
                    if(pass==6) {
                        Console.WriteLine("Probe: rear lights responded, viewing overhead");
                        web.CoreWebView2.PostWebMessageAsJson("{\"frame\":6,\"layout\":0,\"verifyFrame\":true}");
                        return;
                    }
                    if(pass==7) {
                        Console.WriteLine("Probe: overhead responded, returning to car");
                        web.CoreWebView2.PostWebMessageAsJson("{\"frame\":0,\"layout\":0,\"verifyFrame\":true}");
                        return;
                    }
                    if(pass>=8 && pass<=12) {
                        int lens=new int[]{2,7,8,9,1}[pass-8];
                        Console.WriteLine("Probe: testing preset "+lens);
                        web.CoreWebView2.PostWebMessageAsJson("{\"frame\":"+lens+",\"verifyFrame\":true}");
                        return;
                    }
                    if(wallpaper!=null) {
                        if(!wallpaper.Valid(Handle))app.Error("Lost parent");
                        if(Width!=app.Area.Width||Height!=app.Area.Height)app.Error("Invalid native dimensions");
                        Console.WriteLine("Probe: parent, child style and native size survived WebView2 creation");
                    }
                    Console.WriteLine("Probe: WebView2 acknowledged redraw after lens and mouse message");
                    BeginInvoke(new Action(app.ProbeMount));
                    break;
#endif
                case "invalid":
#if SMOKETEST
                    app.Error("View rejected by renderer");
#else
                    app.Frame(1);
#endif
                    break;
                case "failed":Report("3D 场景未能启动。请检查 WebView2 和显卡的 WebGL 2 支持。");break;
                case "frame1":if(wallpaper==null)app.Frame(0);break;
                case "frame2":if(wallpaper==null)app.Frame(1);break;
                case "frame3":if(wallpaper==null)app.Frame(2);break;
                case "frame4":if(wallpaper==null)app.Frame(3);break;
                case "frame5":if(wallpaper==null)app.Frame(4);break;
                case "frame6":if(wallpaper==null)app.Frame(5);break;
                case "frame7":if(wallpaper==null)app.Frame(6);break;
                case "frame8":if(wallpaper==null)app.Frame(7);break;
                case "frame9":if(wallpaper==null)app.Frame(8);break;
                case "frame0":if(wallpaper==null)app.Frame(9);break;
                case "menu":if(wallpaper==null)app.PreviewTools(false);break;
                case "openPhoto":if(wallpaper==null)app.PreviewTools(true);break;
                case "pause":if(wallpaper==null)app.Pause();break;
                case "left":if(wallpaper==null)app.Place(1);break;
                case "right":if(wallpaper==null)app.Place(-1);break;
                case "center":if(wallpaper==null)app.Place(0);break;
            }
        }
        internal void Sync(bool force) {
            if(IsDisposed||Disposing||!ready||broken||web.CoreWebView2==null)return;
            if(wallpaper!=null && (force||wasPaused||ticks++%16==0)) {
                if(!wallpaper.Valid(Handle)){app.Disconnected();return;}
                covered=app.AutoRest&&wallpaper.Covered(app.Monitor);
            }
            bool paused=app.Stop||app.Asleep||app.Locked||covered||WindowState==FormWindowState.Minimized;
            pointer.Interval=paused?291:23;
            Point point;
            try { point=Cursor.Position; }
            catch(System.ComponentModel.Win32Exception) { point=new Point(-100000,-100000); }
            if(!force&&wasPaused==paused&&(paused||point==previous))return;
            previous=point;wasPaused=paused;
            Rectangle area=wallpaper!=null?app.Area:web.RectangleToScreen(web.ClientRectangle);
            double x=0,y=0;
            if(area.Contains(point)&&area.Width>1&&area.Height>1) {
                x=(point.X-area.Left)*2.0/area.Width-1;
                y=(point.Y-area.Top)*2.0/area.Height-1;
            }
            string data=String.Format(CultureInfo.InvariantCulture,
                "{{\"x\":{0:F5},\"y\":{1:F5},\"paused\":{2}",x,y,paused?"true":"false");
            if(previousFrame<0)data+=",\"preview\":"+(wallpaper==null?"true":"false");
            if(previousFrame!=app.Lens) {
                previousFrame=app.Lens;
                data+=",\"frame\":"+app.Lens;
            }
            if(previousLayout!=app.Layout) {
                previousLayout=app.Layout;
                data+=",\"layout\":"+app.Layout;
            }
            if(previousProfile!=app.Profile) {
                previousProfile=app.Profile;
                data+=",\"profile\":"+app.Profile;
            }
            if(previousTake!=app.Take) {
                previousTake=app.Take;
                if(previousTake.Length>0&&!Photograph.Valid(previousTake)){
                    Report("无法读取取景数据。");return;
                }
                data+=",\"take\":\""+previousTake+"\"";
            }
            if(previousStrength!=app.Amount) {
                previousStrength=app.Amount;
                data+=",\"strength\":"+app.Amount.ToString(CultureInfo.InvariantCulture);
            }
            try {web.CoreWebView2.PostWebMessageAsJson(data+"}");}
            catch(InvalidOperationException){if(!Disposing)Report("壁纸窗口已断开。请重新打开 REDLINE。");}
        }
        protected override void Dispose(bool disposing) {
            if(disposing && pointer!=null){pointer.Stop();pointer.Dispose();}
            base.Dispose(disposing);
        }
    }
}
