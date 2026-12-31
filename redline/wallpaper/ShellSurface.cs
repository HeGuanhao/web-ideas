// Windows desktop integration for REDLINE. The host never replaces the
// user's saved wallpaper. Only our own child window and its styles are changed.
using System;
using System.Diagnostics;
using System.Drawing;
using System.Runtime.InteropServices;
using System.Windows.Forms;

namespace Redline {
    internal sealed class ShellSurface {
        internal readonly IntPtr Parent;
        internal readonly IntPtr Above;
        internal readonly bool Layered;
        internal ShellSurface(IntPtr parent, IntPtr above, bool layered) {
            Parent=parent;
            Above=above;
            Layered=layered;
        }
        const int Style=-16, ExStyle=-20;
        const uint Child=0x40000000, Popup=0x80000000;
        const uint LayeredFlag=0x00080000, NoRedirect=0x00200000;
        const uint NoAct=0x08000000, ToolWindow=0x80, AppWindow=0x40000;
        const uint NoActivate=0x10, NewFrame=0x20;
        const uint SetAlpha=0x2, AbortIfHung=0x2;
        [StructLayout(LayoutKind.Sequential)]
        struct Location { public int x,y; }
        [StructLayout(LayoutKind.Sequential)]
        struct RectangleNative { public int left,top,right,bottom; }
        delegate bool Callback(IntPtr h, IntPtr data);
        [DllImport("user32.dll",CharSet=CharSet.Unicode)]
        static extern IntPtr FindWindow(string cls, string title);
        [DllImport("user32.dll",CharSet=CharSet.Unicode)]
        static extern IntPtr FindWindowEx(IntPtr p, IntPtr after, string cls, string title);
        [DllImport("user32.dll")] static extern bool EnumWindows(Callback cb,IntPtr p);
        [DllImport("user32.dll")] static extern bool IsWindow(IntPtr h);
        [DllImport("user32.dll")] static extern bool IsWindowVisible(IntPtr h);
        [DllImport("user32.dll")] static extern bool IsZoomed(IntPtr h);
        [DllImport("user32.dll")] static extern IntPtr GetForegroundWindow();
        [DllImport("user32.dll")] static extern IntPtr GetShellWindow();
        [DllImport("user32.dll")] static extern bool GetWindowRect(IntPtr h,out RectangleNative r);
        [DllImport("user32.dll")] static extern uint GetWindowThreadProcessId(IntPtr h,out uint id);
        [DllImport("user32.dll")] static extern bool ScreenToClient(IntPtr h, ref Location p);
        [DllImport("user32.dll")] static extern IntPtr GetParent(IntPtr h);
        [DllImport("user32.dll",SetLastError=true)] static extern IntPtr SetParent(IntPtr h,IntPtr parent);
        [DllImport("user32.dll",SetLastError=true)] static extern bool SetWindowPos(IntPtr h,IntPtr after,int x,int y,int w,int height,uint flags);
        [DllImport("user32.dll",EntryPoint="GetWindowLongW")] static extern uint ReadStyle(IntPtr h,int k);
        [DllImport("user32.dll",EntryPoint="SetWindowLongW",SetLastError=true)]
        static extern uint WriteStyle(IntPtr h,int k,uint value);
        [DllImport("user32.dll")] static extern bool SetLayeredWindowAttributes(IntPtr h,uint color,byte value,uint flags);
        [DllImport("user32.dll",CharSet=CharSet.Unicode)]
        static extern IntPtr SendMessageTimeout(IntPtr h,uint msg,IntPtr wp,IntPtr lp,uint flags,uint ms,out IntPtr result);
        [DllImport("user32.dll")] static extern bool SetProcessDpiAwarenessContext(IntPtr c);
        [DllImport("user32.dll")] static extern bool SetProcessDPIAware();
        internal static void SetDpi() {
            try { SetProcessDpiAwarenessContext(new IntPtr(-4)); }
            catch(EntryPointNotFoundException) { SetProcessDPIAware(); }
        }
        static bool SameShell(IntPtr h,IntPtr desktop) {
            if(h==IntPtr.Zero || desktop==IntPtr.Zero)return false;
            uint a,b;
            GetWindowThreadProcessId(h,out a);
            GetWindowThreadProcessId(desktop,out b);
            return a!=0 && a==b;
        }
        static IntPtr ChildByClass(IntPtr h,string name) {
            return FindWindowEx(h,IntPtr.Zero,name,null);
        }
        static ShellSurface Locate(IntPtr pm) {
            var def=ChildByClass(pm,"SHELLDLL_DefView");
            var bg=ChildByClass(pm,"WorkerW");
            var desktop=GetShellWindow();
            if(def!=IntPtr.Zero && SameShell(bg,desktop) && ((ReadStyle(pm,ExStyle)&NoRedirect)!=0 || (ReadStyle(def,ExStyle)&LayeredFlag)!=0))
                return new ShellSurface(pm,def,true);
            IntPtr worker=IntPtr.Zero;
            EnumWindows(delegate(IntPtr window,IntPtr ignored) {
                if(ChildByClass(window,"SHELLDLL_DefView")!=IntPtr.Zero && SameShell(window,desktop)) {
                    var candidate=FindWindowEx(IntPtr.Zero,window,"WorkerW",null);
                    if(SameShell(candidate,desktop) && IsWindowVisible(candidate) &&
                       ChildByClass(candidate,"SHELLDLL_DefView")==IntPtr.Zero) {
                        worker=candidate;
                        return false;
                    }
                }
                return true;
            },IntPtr.Zero);
            return worker!=IntPtr.Zero ? new ShellSurface(worker,IntPtr.Zero,false) : null;
        }
        internal static ShellSurface Find(bool prepare) {
            var pm=FindWindow("Progman",null);
            if(!SameShell(pm,GetShellWindow()))return null;
            var current=Locate(pm);
            if(current!=null || !prepare)return current;
            // Request the desktop background layer. Nothing is broadcast to
            // other windows and no explorer settings are changed.
            IntPtr ignored;
            if((ReadStyle(pm,ExStyle)&NoRedirect)!=0) {
                SendMessageTimeout(pm,0x052c,new IntPtr(13),IntPtr.Zero,AbortIfHung,850,out ignored);
                SendMessageTimeout(pm,0x052c,new IntPtr(13),new IntPtr(1),AbortIfHung,850,out ignored);
            }else {
                SendMessageTimeout(pm,0x052c,IntPtr.Zero,IntPtr.Zero,AbortIfHung,1050,out ignored);
            }
            return Locate(pm);
        }
        internal bool Attach(IntPtr window, Rectangle screen) {
            if(!IsWindow(Parent))return false;
            uint style=ReadStyle(window,Style);
            uint extended=ReadStyle(window,ExStyle);
            WriteStyle(window,Style,(style&~Popup)|Child);
            WriteStyle(window,ExStyle,(extended&~AppWindow)|NoAct|ToolWindow|(Layered?LayeredFlag:0U));
            SetParent(window,Parent);
            if(GetParent(window)!=Parent) {
                WriteStyle(window,Style,style);
                WriteStyle(window,ExStyle,extended);
                return false;
            }
            if(Layered && !SetLayeredWindowAttributes(window,0,255,SetAlpha))return false;
            return Fit(window,screen);
        }
        internal bool Fit(IntPtr window, Rectangle bounds) {
            var origin=new Location { x=bounds.Left,y=bounds.Top };
            if(!IsWindow(Parent) || !ScreenToClient(Parent,ref origin))return false;
            return SetWindowPos(window,Above,origin.x,origin.y,bounds.Width,bounds.Height,NoActivate|NewFrame);
        }
        internal bool Valid(IntPtr h) {
            return IsWindow(Parent) && GetParent(h)==Parent && (ReadStyle(h,Style)&Child)!=0;
        }
        // Only geometry is inspected, never window contents, text, or input.
        internal bool Covered(Screen screen) {
            var h=GetForegroundWindow();
            if(h==IntPtr.Zero || h==Parent || h==GetShellWindow() ||
               ChildByClass(h,"SHELLDLL_DefView")!=IntPtr.Zero || !IsWindowVisible(h))return false;
            RectangleNative r;
            if(!GetWindowRect(h,out r))return false;
            var b=IsZoomed(h)?screen.WorkingArea:screen.Bounds;
            return r.left<=b.Left+2 && r.top<=b.Top+2 && r.right>=b.Right-2 && r.bottom>=b.Bottom-2;
        }
        // Exercise the same child-window placement in a process-owned form.
        // This path neither sends a shell message nor touches the desktop.
        internal static bool LocalCheck() {
            using(var window=new Form())
            using(var child=new Form()) {
                window.StartPosition=FormStartPosition.Manual;
                window.Bounds=new Rectangle(15,15,580,340);
                child.FormBorderStyle=FormBorderStyle.None;
                child.ShowInTaskbar=false;
                var s=new ShellSurface(window.Handle,IntPtr.Zero,false);
                var area=window.RectangleToScreen(new Rectangle(4,7,320,196));
                bool ok=s.Attach(child.Handle,area) && s.Valid(child.Handle);
                RectangleNative actual;
                ok=ok && GetWindowRect(child.Handle,out actual) && actual.right-actual.left==320 && actual.bottom-actual.top==196;
                return ok;
            }
        }
    }
}
