using System;
using System.Drawing;
using System.Drawing.Imaging;
using System.Drawing.Drawing2D;
using System.Windows.Forms;
using System.Diagnostics;
using System.Collections.Generic;
using System.Linq;
using System.IO;
using Microsoft.Win32;

namespace Pepepet {
    public sealed class Drawing {
        public List<Point> Points=new List<Point>();
        public bool Area;
        public List<Mark> Tags=new List<Mark>();
    }
    sealed class Wallpaper : IDisposable {
        public readonly Rectangle Bounds;
        public World Map;
        public Drawing Marks=new Drawing();
        public readonly string FileName;
        readonly string saveFile;
        public Bitmap Photo;
        public bool Busy, Failed;
        public Wallpaper(Rectangle bounds,string file) {
            Bounds=bounds;FileName=file;
            Map=new World{width=bounds.Width,height=bounds.Height};
            Photo=new Bitmap(bounds.Width,bounds.Height,PixelFormat.Format24bppRgb);
            using(var g=Graphics.FromImage(Photo)){
                g.Clear(SystemColors.Desktop);
                if(File.Exists(file)){
                    using(var img=Image.FromFile(file)){
                        string mode=Registry.GetValue(@"HKEY_CURRENT_USER\Control Panel\Desktop","WallpaperStyle","10").ToString();
                        double sx=bounds.Width/(double)img.Width,sy=bounds.Height/(double)img.Height;
                        double scale=mode=="6"?Math.Min(sx,sy):mode=="0"?1:Math.Max(sx,sy);
                        int w=mode=="2"?bounds.Width:(int)Math.Round(img.Width*scale);
                        int h=mode=="2"?bounds.Height:(int)Math.Round(img.Height*scale);
                        g.DrawImage(img,new Rectangle((bounds.Width-w)/2,(bounds.Height-h)/2,w,h));
                    }
                }
            }
            long stamp=File.Exists(file)?File.GetLastWriteTimeUtc(file).Ticks:0;
            saveFile=Path.Combine(Data.Local,"map-"+stamp+"-"+bounds.Width+"x"+bounds.Height+".json");
            if(File.Exists(saveFile)){
                try{Marks=Data.Read<Drawing>(saveFile)??new Drawing();}
                catch(System.Runtime.Serialization.SerializationException){Marks=new Drawing();}
            }
        }
        public void Save(){Data.Save(saveFile,Marks);}
        public void Dispose(){Photo.Dispose();}
        public IEnumerable<Mark> Objects {
            get{return Marks.Tags.Concat(Map.objects).Where(m=>m.reason==null && Data.Motifs.ContainsKey(m.kind) && m.paths.Length>0);}
        }
        public static bool Available {
            get{return File.Exists(Path.Combine(Data.Home,"Vision","PepepetVision","PepepetVision.exe"));}
        }
        public World Analyze(int size) {
            string folder=Path.Combine(Path.GetTempPath(),"Pepepet-"+Guid.NewGuid().ToString("N"));
            string vision=Path.Combine(Data.Home,"Vision");
            Directory.CreateDirectory(folder);
            try{
                string image=Path.Combine(folder,"input.png");
                lock(Photo)Photo.Save(image,ImageFormat.Png);
                var info=new ProcessStartInfo(Path.Combine(vision,"PepepetVision","PepepetVision.exe"),
                    "\""+vision+"\" \""+image+"\" \""+folder+"\" "+size);
                info.UseShellExecute=false;info.CreateNoWindow=true;
                info.WorkingDirectory=vision;
                using(var p=Process.Start(info)){
                    if(!p.WaitForExit(120000)){p.Kill();p.WaitForExit();throw new TimeoutException();}
                    if(p.ExitCode!=0)throw new InvalidDataException("Vision process "+p.ExitCode);
                }
                var map=Data.Read<World>(Path.Combine(folder,"world.json"));
                if(map.width!=Bounds.Width || map.height!=Bounds.Height)throw new InvalidDataException("Wallpaper size");
                return map;
            } finally {
                try{Directory.Delete(folder,true);}catch(IOException){}
            }
        }
        public Point ScreenPoint(Point p){return new Point(Bounds.X+p.X,Bounds.Y+p.Y);}
        public Point Pixel(Point p){return new Point(p.X-Bounds.X,p.Y-Bounds.Y);}
        public Point Next(Point screen,Random random) {
            var route=Marks.Points;
            Point p=Pixel(screen);
            if(route.Count==0)return p;
            if(!Marks.Area || route.Count<3){
                int nearest=Enumerable.Range(0,route.Count).OrderBy(i=>Motion.Distance(p,route[i])).First();
                if(route.Count==1 || Motion.Distance(p,route[nearest])>2)return route[nearest];
                int dir=nearest==0?1:nearest==route.Count-1?-1:random.Next(2)==0?-1:1;
                return route[nearest+dir];
            }
            using(var path=new GraphicsPath()){
                path.AddPolygon(route.ToArray());
                var box=Rectangle.Ceiling(path.GetBounds());
                if(!path.IsVisible(p))p=route[0];
                for(int k=0;k<100;k++){
                    var q=new Point(random.Next(box.Left,box.Right),random.Next(box.Top,box.Bottom));
                    if(!path.IsVisible(q))continue;
                    int steps=Math.Max(1,(int)Motion.Distance(p,q));
                    if(Enumerable.Range(1,steps).All(i=>path.IsVisible(Motion.Mix(p,q,i/(double)steps))))return q;
                }
                return p;
            }
        }
    }

    // Draw in the same top-left pixel system as the analyzer. Zoom only at
    // the UI boundary, so a slanted line remains slanted at any window size.
    sealed class MapEditor : Form {
        readonly Wallpaper world;
        readonly PictureBox canvas=new PictureBox{Dock=DockStyle.Fill,BackColor=Color.Black};
        readonly FlowLayoutPanel tools=new FlowLayoutPanel{Dock=DockStyle.Top,Height=44,Padding=new Padding(4)};
        readonly Label hint=new Label{Dock=DockStyle.Bottom,Height=32,TextAlign=ContentAlignment.MiddleCenter};
        readonly List<Point> stroke=new List<Point>();
        readonly List<Mark> tags;
        bool drawing,area;
        public Point? Destination;
        string T(string s){return Data.Translate(s);}
        public MapEditor(Wallpaper w) {
            world=w;tags=w.Marks.Tags.ToList();stroke.AddRange(w.Marks.Points);area=w.Marks.Area;
            Text="Pepepet · "+T("Карта обоев");StartPosition=FormStartPosition.CenterScreen;
            Size=new Size(980,660);MinimumSize=new Size(660,440);
            Controls.Add(canvas);Controls.Add(tools);Controls.Add(hint);
            ButtonFor("Точка / путь",delegate{area=false;stroke.Clear();RefreshMap();});
            ButtonFor("Зона",delegate{area=true;stroke.Clear();RefreshMap();});
            ButtonFor("Край экрана",delegate{area=false;stroke.Clear();Apply();});
            ButtonFor("Посадить на рабочий стол",Apply);
            ButtonFor("Отмена",Close);
            canvas.Resize+=delegate{canvas.Invalidate();};
            canvas.Paint+=PaintMap;
            canvas.MouseDown+=delegate(object sender,MouseEventArgs e){
                if(!Viewport.Contains(e.Location))return;
                var p=Pixel(e.Location);
                if(e.Button==MouseButtons.Right){TagMenu(p,e.Location);return;}
                if(e.Button!=MouseButtons.Left)return;
                drawing=true;stroke.Clear();stroke.Add(p);RefreshMap();
            };
            canvas.MouseMove+=delegate(object sender,MouseEventArgs e){
                if(!drawing || !Viewport.Contains(e.Location))return;
                var p=Pixel(e.Location);
                if(Motion.Distance(stroke.Last(),p)>=10){stroke.Add(p);canvas.Invalidate();}
            };
            canvas.MouseUp+=delegate(object sender,MouseEventArgs e){
                if(!drawing)return;
                drawing=false;
                if(Viewport.Contains(e.Location) && Motion.Distance(stroke.Last(),Pixel(e.Location))>=3)stroke.Add(Pixel(e.Location));
                RefreshMap();
            };
            if(world.Busy){
                var pending=new Timer{Interval=250};
                pending.Tick+=delegate{if(!world.Busy){pending.Stop();RefreshMap();}};
                FormClosed+=delegate{pending.Dispose();};
                pending.Start();
            }
            RefreshMap();
        }
        void ButtonFor(string text,Action clicked) {
            var b=new Button{Text=T(text),AutoSize=true,AutoSizeMode=AutoSizeMode.GrowAndShrink,Padding=new Padding(4)};
            b.Click+=delegate{clicked();};tools.Controls.Add(b);
        }
        void RefreshMap(){
            hint.Text=world.Failed?T("Нет данных")+" · "+T("Точка / путь"):
                T(area?"Обведите свободную область мышью. Кот будет выбирать места внутри неё.":
                  "Щёлкните для посадки или зажмите кнопку и нарисуйте любой путь. Замкнутый контур создаёт зону.");
            canvas.Invalidate();
        }
        Rectangle Viewport {
            get{
                double f=Math.Min(canvas.Width/(double)world.Bounds.Width,canvas.Height/(double)world.Bounds.Height);
                int w=Math.Max(1,(int)(f*world.Bounds.Width)),h=Math.Max(1,(int)(f*world.Bounds.Height));
                return new Rectangle((canvas.Width-w)/2,(canvas.Height-h)/2,w,h);
            }
        }
        Point Pixel(Point q){
            var box=Viewport;
            return new Point((q.X-box.X)*world.Bounds.Width/box.Width,(q.Y-box.Y)*world.Bounds.Height/box.Height);
        }
        Point View(Point p){
            var box=Viewport;
            return new Point(box.X+p.X*box.Width/world.Bounds.Width,box.Y+p.Y*box.Height/world.Bounds.Height);
        }
        void PaintMap(object sender,PaintEventArgs e){
            var g=e.Graphics;g.SmoothingMode=SmoothingMode.AntiAlias;
            lock(world.Photo)g.DrawImage(world.Photo,Viewport);
            foreach(var s in world.Map.spots){
                var a=View(new Point(s.left,s.y));var b=View(new Point(s.right,s.y));
                using(var pen=new Pen(Color.SpringGreen,3))g.DrawLine(pen,a,b);
            }
            foreach(var obj in world.Map.objects.Concat(tags).Where(o=>o.reason==null && o.paths.Length>0)){
                var p=View(obj.Bounds.Location);
                var text=T(obj.label);var sz=g.MeasureString(text,Font);
                g.FillRectangle(Brushes.Black,p.X,p.Y,sz.Width+4,sz.Height+2);
                g.DrawString(text,Font,Brushes.White,p.X+2,p.Y+1);
            }
            if(world.Busy)g.DrawString(T("Анализ…"),Font,Brushes.Gold,Viewport.Left+6,Viewport.Top+6);
            var line=stroke.Select(View).ToArray();
            using(var pen=new Pen(Color.Gold,3)){
                if(line.Length>1)g.DrawLines(pen,line);
                if(area && line.Length>=3)g.DrawLine(pen,line[0],line.Last());
                if(line.Length>0)g.FillEllipse(Brushes.Gold,line[0].X-5,line[0].Y-5,10,10);
            }
        }
        void TagMenu(Point p,Point mouse){
            var menu=new ContextMenuStrip();
            foreach(var mark in tags.Where(o=>o.Bounds.Contains(p)))
                menu.Items.Add(T("Убрать отметку")+" · "+T(mark.label),null,delegate{tags.Remove(mark);RefreshMap();});
            foreach(var group in Data.Motifs.Values.GroupBy(m=>m.group)){
                var root=new ToolStripMenuItem(T(group.Key));menu.Items.Add(root);
                foreach(var obj in group.OrderBy(m=>T(m.label))){
                    root.DropDownItems.Add(T(obj.label),null,delegate{
                        tags.Add(new Mark{kind=obj.kind,label=obj.label,source="manual",confidence=1,
                            paths=new[]{new[]{new[]{p.X-20,p.Y-20},new[]{p.X+20,p.Y+20}}}});
                        RefreshMap();
                    });
                }
            }
            menu.Closed+=delegate{BeginInvoke((Action)menu.Dispose);};
            menu.Show(canvas,mouse);
        }
        void Apply(){
            if(area && stroke.Count<3){hint.Text=T("Обведите область вокруг места прогулки.");return;}
            bool closed=area || (stroke.Count>4 && Motion.Distance(stroke[0],stroke.Last())<20);
            world.Marks=new Drawing{Area=closed,Points=stroke.ToList(),Tags=tags};
            if(stroke.Count>0){
                var p=stroke[0];
                if(closed)p=world.Next(world.ScreenPoint(p),new Random());
                Destination=world.ScreenPoint(p);
            }
            world.Save();DialogResult=DialogResult.OK;Close();
        }
    }
}
