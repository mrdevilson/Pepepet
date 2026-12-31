using System;
using System.ComponentModel;
using System.Diagnostics;
using System.Drawing;
using System.IO;
using System.Linq;
using System.Collections.Generic;
using System.Windows.Forms;

namespace Pepepet {
    sealed partial class Pet : Form {
        readonly Timer timer=new Timer{Interval=10};
        readonly Stopwatch clock=Stopwatch.StartNew();
        readonly NotifyIcon tray=new NotifyIcon();
        readonly Random random=new Random();
        readonly Motion motion;
        readonly bool testing;
        Preferences prefs {get{return Data.Pref;}}
        readonly Rectangle desktop=Screen.PrimaryScreen.Bounds;
        Rectangle Area {get{return Screen.FromPoint(motion.Feet).WorkingArea;}}
        bool tracking {get{return prefs.Front && prefs.Windows;}}
        List<Edge> edges=new List<Edge>();
        Wallpaper wallpaper;
        double nextFrame,refreshAt,pressedAt,lastReaction=-100,lastMapCheck=-100;
        int idleCycles,clicks,carry;
        double scale=1;
        string previousIdle="Idle",cachedFrame;
        bool paused,pressed,dragging,manual,closing;
        Point pressedAtPoint,grabOffset;
        Sample drawn;
        Bitmap photo;
        Icon icon;
        double Now {get{return clock.Elapsed.TotalSeconds;}}
        string T(string key){return Data.Translate(key);}
        public Pet(bool smoke) {
            testing=smoke;
            var a=Screen.PrimaryScreen.WorkingArea;
            motion=new Motion(new Point(a.Right-prefs.Size,a.Bottom));
            Text="Pepepet";
            FormBorderStyle=FormBorderStyle.None;ShowInTaskbar=false;
            StartPosition=FormStartPosition.Manual;
            Bounds=new Rectangle(motion.Feet.X-prefs.Size/2,motion.Feet.Y-prefs.Size,prefs.Size,prefs.Size);
            TopMost=prefs.Front;
            using(var image=new Bitmap(Data.Frame("Idle",0)))
            using(var thumb=new Bitmap(image,48,48)){
                IntPtr handle=thumb.GetHicon();
                try{icon=(Icon)Icon.FromHandle(handle).Clone();}
                finally{Native.DestroyIcon(handle);}
            }
            Icon=icon;tray.Icon=icon;tray.Text="Pepepet";
            tray.MouseClick+=delegate{ShowMenu();};
            timer.Tick+=delegate{TickPet();};
            Shown+=delegate{
                Native.Layer(Handle,prefs.Front);
                tray.Visible=!testing;
                DrawPet();
                if(!testing){Rest();timer.Start();}
            };
            FormClosed+=delegate{
                closing=true;timer.Stop();tray.Visible=false;tray.Dispose();timer.Dispose();
                if(photo!=null)photo.Dispose();
                icon.Dispose();
                if(wallpaper!=null && !wallpaper.Busy)wallpaper.Dispose();
            };
        }
        protected override bool ShowWithoutActivation {get{return true;}}
        protected override CreateParams CreateParams {
            get {
                var cp=base.CreateParams;
                cp.ExStyle|=0x80000|0x80|0x08000000; // layered, tool window, no activation
                return cp;
            }
        }
        void DrawPet(){
            var f=motion.Current;
            string file=Data.Frame(f.Stem,f.Index);
            if(file!=cachedFrame){
                var next=new Bitmap(file);
                if(photo!=null)photo.Dispose();
                photo=next;cachedFrame=file;
            }
            Native.Present(Handle,photo,f.Feet,(int)Math.Round(prefs.Size*scale),f.Height,f.Right,f.Pivot);
            drawn=f;
        }
        void Rest(){
            idleCycles=random.Next(5,11);
            motion.Pose("Idle");previousIdle="Idle";
        }
        void RefreshEdges(){
            edges=tracking?Native.Ledges(Area,prefs.Size,IntPtr.Zero):new List<Edge>();
            Edge old=motion.Goal??motion.Support;
            if(old==null)return;
            var edge=edges.Where(e=>e.Handle==old.Handle).OrderBy(e=>Math.Abs(e.Clamp(motion.Feet.X)-motion.Feet.X)).FirstOrDefault();
            if(edge==null){Fall(old.Handle);return;}
            if(old.Frame!=edge.Frame || old.Left!=edge.Left || old.Right!=edge.Right){
                motion.Follow(edge);drawn=null;
            }
        }
        void TickPet(){
            if(paused || closing)return;
            double now=Now;
            if(pressed && !dragging && prefs.Mint && now-pressedAt>.26)dragging=true;
            if(pressed){
                if(dragging && now>=nextFrame){
                    var p=Cursor.Position;p.Offset(grabOffset);
                    motion.Carry(p,carry++);scale=1;DrawPet();nextFrame=now+.04;
                }
                return;
            }
            if(now>=refreshAt){
                refreshAt=now+.105;
                if(motion.Goal!=null || motion.Support!=null)RefreshEdges();

            }
            if(now<nextFrame && drawn!=null)return;
            if(!motion.Busy)Decide();
            if(nextFrame<now-.1)nextFrame=now;
            for(int i=0;i<4 && nextFrame<=now && motion.Busy;i++){
                motion.Next();
                nextFrame+=1.0/motion.Current.Rate;
            }
            double desired=1;
            if(wallpaper!=null && prefs.Perspective && motion.Goal==null && motion.Support==null &&
               desktop.Contains(motion.Feet) && motion.Feet.Y<Area.Bottom-2 && motion.Current.Stem!="Fall")
                desired=wallpaper.Map.Scale(wallpaper.Pixel(motion.Feet));
            scale+=(desired-scale)*.18;
            if(drawn!=motion.Current || Math.Abs(scale-desired)>.005)DrawPet();
        }
        void Decide(){
            if(motion.Goal!=null){motion.Land();return;}
            if(motion.Sleeping){motion.SleepLoop();return;}
            if(!motion.Current.Stem.StartsWith("Idle") || idleCycles<=0){Rest();return;}
            if(--idleCycles>0){
                string next="Idle";
                if(prefs.Auto)do{next=Data.Idle[random.Next(Data.Idle.Length)];}while(next==previousIdle);
                motion.Pose(next);previousIdle=next;return;
            }
            if(motion.Support==null && desktop.Contains(motion.Feet)){
                EnsureMap(false);
                if(ReactNearby(false))return;
            }
            if(!prefs.Auto){Walk("Walk");return;}
            if(!manual && tracking && motion.Support==null && random.Next(5)==0 && Climb())return;
            if(random.Next(3)!=0){Walk("Walk");return;}
            var choices=prefs.Mint?new[]{"Wash","Knead","Stretch","Wave","Ball","Sneak","Sit","Run","Butterfly","Roll","Shake","ChaseTail"}:
                new[]{"Sit","Stretch","Wave","Jump"};
            Perform(choices[random.Next(choices.Length)]);
        }
        void Walk(string gait){
            var p=motion.Feet;
            var a=Area;
            int lo=a.Left+prefs.Size/2,hi=a.Right-prefs.Size/2;
            if(manual && wallpaper!=null && wallpaper.Marks.Points.Count>0){
                var q=wallpaper.ScreenPoint(wallpaper.Next(p,random));
                if(Motion.Distance(q,p)<1){Rest();return;}
                motion.Walk(q,gait,scale);return;
            }
            if(motion.Support!=null){lo=motion.Support.Left;hi=motion.Support.Right;}
            else if(wallpaper!=null && desktop.Contains(p) && p.Y<a.Bottom-3){
                var pix=wallpaper.Pixel(p);
                var s=wallpaper.Map.spots.Concat(wallpaper.Map.bands).FirstOrDefault(v=>Math.Abs(v.y-pix.Y)<4 && v.left<=pix.X && v.right>=pix.X);
                if(s==null){Rest();return;}
                lo=Math.Max(lo,desktop.Left+s.left+prefs.Size/6);
                hi=Math.Min(hi,desktop.Left+s.right-prefs.Size/6);
            }
            if(hi-lo<6){Rest();return;}
            int dist=(int)Math.Round(prefs.Size*scale*(.54+random.NextDouble()*1.04));
            int x=p.X<(lo+hi)/2?Math.Min(hi,p.X+dist):Math.Max(lo,p.X-dist);
            motion.Walk(new Point(x,p.Y),gait,scale);
        }
        void Perform(string action){
            if(Data.Clips[action].speed>0)Walk(action);
            else {
                motion.Pose(action);
                if(action=="Lift" || action=="Squirm")motion.Pose("Held");
                if(action=="Held" || action=="Lift" || action=="Squirm")motion.Pose("Fall");
                if(action=="Held" || action=="Lift" || action=="Squirm" || action=="Fall")motion.Pose("Land");
            }
        }
        void Command(string action){
            if(motion.Goal!=null){Fall(IntPtr.Zero);return;}
            motion.Interrupt();idleCycles=0;Perform(action);nextFrame=Now;
        }
        bool Climb(){
            if(!tracking || motion.Goal!=null)return false;
            RefreshEdges();
            var p=motion.Feet;
            var e=edges.Where(v=>motion.Support==null || motion.Support.Handle!=v.Handle)
                .OrderBy(v=>Motion.Distance(p,new Point(v.Clamp(p.X),v.Y))).FirstOrDefault();
            if(e==null)return false;
            manual=false;idleCycles=0;motion.Climb(e,Area);return true;
        }
        void Fall(IntPtr excluded){
            manual=false;idleCycles=0;
            var p=motion.Feet;var area=Area;
            int x=Math.Max(area.Left+prefs.Size*42/100,Math.Min(area.Right-prefs.Size*42/100,p.X));
            Point landing=new Point(x,area.Bottom);
            Edge edge=null;
            if(tracking)foreach(var e in edges)
                if(e.Handle!=excluded && e.Left<=x && x<=e.Right && e.Y>p.Y+2 && e.Y<landing.Y){
                    landing.Y=e.Y;edge=e;
                }
            if(wallpaper!=null && desktop.Contains(p)){
                foreach(var s in wallpaper.Map.spots.Concat(wallpaper.Map.bands)){
                    int y=desktop.Top+s.y;
                    if(x>=desktop.Left+s.left && x<=desktop.Left+s.right && y>p.Y+2 && y<landing.Y){
                        landing.Y=y;edge=null;
                    }
                }
            }
            motion.Fall(landing,edge);
        }
        protected override void OnMouseDown(MouseEventArgs e){
            base.OnMouseDown(e);
            if(e.Button==MouseButtons.Right){ShowMenu();return;}
            if(e.Button!=MouseButtons.Left)return;
            pressed=true;pressedAt=Now;pressedAtPoint=Cursor.Position;carry=0;
            grabOffset=new Point(motion.Feet.X-pressedAtPoint.X,motion.Feet.Y-pressedAtPoint.Y);
            Capture=true;
        }
        protected override void OnMouseMove(MouseEventArgs e){
            base.OnMouseMove(e);
            if(pressed && Motion.Distance(pressedAtPoint,Cursor.Position)>4){
                if(!dragging){nextFrame=Now;EnsureMap(false);}
                dragging=true;
            }
        }
        protected override void OnMouseUp(MouseEventArgs e){
            base.OnMouseUp(e);
            if(!pressed || e.Button!=MouseButtons.Left)return;
            pressed=false;Capture=false;
            if(dragging){
                dragging=false;
                var p=Cursor.Position;p.Offset(grabOffset);
                var screen=Screen.FromPoint(Cursor.Position).WorkingArea;
                p.Y=Math.Max(screen.Top+prefs.Size*2/3,Math.Min(screen.Bottom-1,p.Y));
                p.X=Math.Max(screen.Left,Math.Min(screen.Right-1,p.X));
                motion.Reset(p);RefreshEdges();Fall(IntPtr.Zero);return;
            }
            if(motion.Sleeping){Command(prefs.Auto?"Stretch":"Idle");return;}
            if(!prefs.Auto){ReactNearby(true);return;}
            var clicksList=prefs.Mint?new[]{"Pet","Wave","Ball","Jump","Beg","Knead","Dance"}:new[]{"Pet","Wave","Jump","Stretch"};
            Command(clicksList[clicks++%clicksList.Length]);
        }
        protected override void OnMouseCaptureChanged(EventArgs e){
            base.OnMouseCaptureChanged(e);
            if(pressed && !Capture && !closing){
                // Normal release also clears capture. Let MouseUp process it first.
                BeginInvoke((Action)delegate{
                if(!pressed || Capture || closing)return;
                pressed=false;
                if(dragging){dragging=false;RefreshEdges();Fall(IntPtr.Zero);}
                });
            }
        }
    }
}
