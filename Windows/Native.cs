using System;
using System.Collections.Generic;
using System.ComponentModel;
using System.Diagnostics;
using System.Drawing;
using System.Drawing.Drawing2D;
using System.Drawing.Imaging;
using System.Runtime.InteropServices;
using System.Text;
using System.Windows.Forms;

namespace Pepepet {
    sealed class Edge {
        internal IntPtr Handle;
        internal int Left,Right,Y;
        internal Rectangle Frame;
        internal int Clamp(int x){return Math.Max(Left,Math.Min(Right,x));}
    }

    static class Native {
        [StructLayout(LayoutKind.Sequential)] struct Rect {
            public int left,top,right,bottom;
            public Rectangle Bounds { get{return Rectangle.FromLTRB(left,top,right,bottom);} }
        }
        [StructLayout(LayoutKind.Sequential,Pack=1)] struct Blend {
            public byte op,flags,opacity,alpha;
        }
        delegate bool WindowCallback(IntPtr h,IntPtr l);
        [DllImport("user32.dll")] static extern bool EnumWindows(WindowCallback cb,IntPtr param);
        [DllImport("user32.dll")] static extern bool GetWindowRect(IntPtr hwnd,out Rect rect);
        [DllImport("user32.dll")] static extern uint GetWindowThreadProcessId(IntPtr hwnd,out int pid);
        [DllImport("user32.dll")] static extern bool IsIconic(IntPtr hwnd);
        [DllImport("user32.dll")] static extern bool IsWindowVisible(IntPtr hwnd);
        [DllImport("user32.dll")] static extern bool IsZoomed(IntPtr hwnd);
        [DllImport("user32.dll")] static extern int GetWindowLong(IntPtr hwnd,int index);
        [DllImport("user32.dll")] static extern IntPtr GetShellWindow();
        [DllImport("user32.dll")] static extern bool SetWindowPos(IntPtr hwnd,IntPtr after,int x,int y,int cx,int cy,uint flags);
        [DllImport("dwmapi.dll")] static extern int DwmGetWindowAttribute(IntPtr hwnd,int key,out int value,int size);
        [DllImport("dwmapi.dll")] static extern int DwmGetWindowAttribute(IntPtr hwnd,int key,out Rect value,int size);
        [DllImport("user32.dll",CharSet=CharSet.Unicode)]
        static extern bool SystemParametersInfo(uint action,uint length,StringBuilder path,uint flags);
        [DllImport("user32.dll")] internal static extern bool SetProcessDPIAware();
        [DllImport("user32.dll")] internal static extern bool DestroyIcon(IntPtr icon);
        [DllImport("user32.dll",SetLastError=true)]
        static extern bool UpdateLayeredWindow(IntPtr handle,IntPtr dst,ref Point pos,ref Size size,
            IntPtr src,ref Point zero,int key,ref Blend blend,int flags);
        [DllImport("gdi32.dll")] static extern IntPtr CreateCompatibleDC(IntPtr dc);
        [DllImport("gdi32.dll")] static extern IntPtr SelectObject(IntPtr dc,IntPtr obj);
        [DllImport("gdi32.dll")] static extern bool DeleteObject(IntPtr obj);
        [DllImport("gdi32.dll")] static extern bool DeleteDC(IntPtr dc);

        internal static string Wallpaper() {
            var path=new StringBuilder(32768);
            return SystemParametersInfo(115,(uint)path.Capacity,path,0)?path.ToString():"";
        }
        internal static void Layer(IntPtr hwnd,bool front){
            // No resize, move or activation. Desktop mode goes behind ordinary apps.
            SetWindowPos(hwnd,new IntPtr(front?-1:1),0,0,0,0,0x13);
        }
        internal static List<Edge> Ledges(Rectangle area,int size,IntPtr testWindow) {
            var edges=new List<Edge>();
            var above=new List<Rectangle>();
            int self;
            using(var process=Process.GetCurrentProcess())self=process.Id;
            var shell=GetShellWindow();
            EnumWindows(delegate(IntPtr h,IntPtr ignored){
                int pid,cloaked;
                GetWindowThreadProcessId(h,out pid);
                if(testWindow!=IntPtr.Zero ? h!=testWindow : pid==self)return true;
                if(h==shell || !IsWindowVisible(h) || IsIconic(h) || (GetWindowLong(h,-20)&0x80)!=0)return true;
                if(DwmGetWindowAttribute(h,14,out cloaked,4)==0 && cloaked!=0)return true;
                Rect raw;
                if(DwmGetWindowAttribute(h,9,out raw,16)!=0 && !GetWindowRect(h,out raw))return true;
                Rectangle r=raw.Bounds;
                if(!area.IntersectsWith(r) || r.Width<25 || r.Height<28)return true;
                if(!IsZoomed(h) && r.Top>=area.Top+size*.62 && r.Top<area.Bottom-12 && r.Width>=Math.Max(146,size*.78) && r.Height>=85){
                    int lo=Math.Max(area.Left+size*43/100,r.Left+size/4);
                    int hi=Math.Min(area.Right-size*43/100,r.Right-size/4);
                    // Subtract the spans covered by nearer windows, in Z order.
                    var spans=new List<Point>{new Point(lo,hi)};
                    foreach(Rectangle top in above){
                        if(top.Bottom<=r.Top-size*.58 || top.Top>=r.Top+4)continue;
                        int a=top.Left-size/3,b=top.Right+size/3;
                        var keep=new List<Point>();
                        foreach(var s in spans){
                            if(s.X<a)keep.Add(new Point(s.X,Math.Min(s.Y,a)));
                            if(s.Y>b)keep.Add(new Point(Math.Max(s.X,b),s.Y));
                        }
                        spans=keep;
                    }
                    foreach(var s in spans)if(s.Y-s.X>=Math.Max(22,size*.13))
                        edges.Add(new Edge{Handle=h,Frame=r,Left=s.X,Right=s.Y,Y=r.Top+4});
                }
                above.Add(r);
                return true;
            },IntPtr.Zero);
            return edges;
        }
        internal static void Present(IntPtr hwnd,Bitmap frame,Point feet,int side,double anchor,bool flip,double pivot) {
            var at=new Point(feet.X-(int)Math.Round(side*pivot),feet.Y-(int)Math.Round(side*anchor));
            var zero=Point.Empty;
            var size=new Size(side,side);
            using(var output=new Bitmap(side,side,PixelFormat.Format32bppPArgb)){
                using(var g=Graphics.FromImage(output)){
                    g.CompositingMode=CompositingMode.SourceCopy;
                    g.InterpolationMode=InterpolationMode.HighQualityBicubic;
                    g.PixelOffsetMode=PixelOffsetMode.HighQuality;
                    if(flip){g.TranslateTransform(side,0);g.ScaleTransform(-1,1);}
                    g.DrawImage(frame,new Rectangle(Point.Empty,size),0,0,frame.Width,frame.Height,GraphicsUnit.Pixel);
                }
                IntPtr bitmap=output.GetHbitmap(Color.FromArgb(0)),dc=CreateCompatibleDC(IntPtr.Zero);
                IntPtr previous=SelectObject(dc,bitmap);
                try{
                    var blend=new Blend{opacity=255,alpha=1};
                    if(!UpdateLayeredWindow(hwnd,IntPtr.Zero,ref at,ref size,dc,ref zero,0,ref blend,2))
                        throw new Win32Exception(Marshal.GetLastWin32Error());
                } finally {
                    SelectObject(dc,previous);DeleteObject(bitmap);DeleteDC(dc);
                }
            }
        }
    }
}
