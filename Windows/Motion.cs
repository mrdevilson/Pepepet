using System;
using System.Collections.Generic;
using System.Drawing;
using System.Linq;

namespace Pepepet {
    sealed class Sample {
        public string Stem;
        public int Index,Rate;
        public Point Feet;
        public bool Right;
        public double Pivot,Height;
    }
    // Positions throughout the planner are world-space paw contacts, in
    // physical screen pixels. No matter which frame is visible, resizing the
    // transparent host never moves this contact.
    sealed class Motion {
        readonly Queue<Sample> queue=new Queue<Sample>();
        public Sample Current {get;private set;}
        public bool Busy {get{return queue.Count>0;}}
        public bool Sleeping;
        public Edge Support,Goal;
        public Point Feet {get{return Current.Feet;}}
        public int Size {get{return Data.Pref.Size;}}
        Point cursor;
        bool right;
        static double Clamp(double t){return Math.Min(1,Math.Max(0,t));}
        static double Ease(double t){t=Clamp(t);return t*t*(3-2*t);}
        public static double Distance(Point a,Point b) {
            double dx=a.X-b.X,dy=a.Y-b.Y;
            return Math.Sqrt(dx*dx+dy*dy);
        }
        public static Point Mix(Point a,Point b,double t) {
            return new Point((int)Math.Round(a.X+(b.X-a.X)*t),(int)Math.Round(a.Y+(b.Y-a.Y)*t));
        }
        public Motion(Point start){Reset(start);}
        public void Reset(Point feet){
            right=Current!=null && Current.Right;
            queue.Clear();Support=Goal=null;Sleeping=false;
            cursor=feet;Add("Idle",0,25,feet);Next();
        }
        public void Interrupt(){
            queue.Clear();Goal=null;
            cursor=Feet;right=Current.Right;
            if(Sleeping)Ramp("Sleep",false);
            Sleeping=false;
        }
        void Add(string name,int i,int fps,Point feet,double pivot=-1,double anchor=.89){
            queue.Enqueue(new Sample{Stem=name,Index=i,Rate=fps,Feet=feet,Right=right,
                         Pivot=pivot>=0?pivot:(right?.58:.42),Height=anchor});
            cursor=feet;
        }
        public void Next(){
            if(queue.Count>0)Current=queue.Dequeue();
        }
        void Ramp(string name,bool entering){
            for(int i=0;i<10;i++){
                int k=entering?i:9-i;
                Add(name+"In",k,25,cursor,-1,.89+(name=="Sleep"?.003*k:0));
            }
        }
        public void Pose(string name){
            if(name=="Sit" || name=="Sleep")Ramp(name,true);
            Sleeping=name=="Sleep";
            var clip=Data.Clips[name];
            for(int i=0;i<clip.frames;i++)Add(name,i,clip.fps,cursor,-1,Sleeping?.92:.89);
            if(name=="Sit")Ramp(name,false);
        }
        public void SleepLoop(){
            var sleep=Data.Clips["Sleep"];
            for(int i=0;i<sleep.frames;i++)Add("Sleep",i,sleep.fps,cursor,-1,.92);
        }
        void Face(bool direction){
            if(direction==right)return;
            for(int i=0;i<24;i++){
                if(i==12)right=direction;
                int f=Math.Min(i,24-i);
                Add("Pivot",f,60,cursor,.5+(right?.08:-.08)*(1-Ease(f/12.0)));
            }
        }
        public void Walk(Point target,string gait,double scale){
            Point start=cursor;
            double distance=Distance(start,target);
            if(distance<1)return;
            if(Math.Abs(target.X-start.X)>Size*.06)Face(target.X>start.X);
            var clip=Data.Clips[gait];
            bool mint=Data.Pref.Mint;
            int count=mint?clip.frames:20, enter=mint?clip.entry:10, stop=mint?clip.exit:10;
            int slot=mint?count/8:count,rate=mint?clip.fps:25;
            double speed=Size*scale*(mint?clip.speed:.012);
            int steps=Math.Max(0,(int)Math.Round((distance/speed-(enter+stop)*.5)/slot))*slot;
            double total=steps+(enter+stop)*.5;
            for(int i=0;i<enter;i++){
                double t=(i+1.0)/enter;
                Add(gait+"In",i,rate,Mix(start,target,enter*t*t*t*(1-.5*t)/total));
            }
            for(int i=0;i<steps;i++)Add(gait,i%count,rate,Mix(start,target,(enter*.5+i+1)/total));
            for(int i=0;i<stop;i++){
                double t=1-(i+1.0)/stop;
                string bank=mint?gait+"Stop"+((steps%count)/slot)+"_":gait+"In";
                Add(bank,mint?i:stop-i-1,rate,Mix(start,target,1-stop*t*t*t*(1-.5*t)/total));
            }
        }
        public void Travel(Point at,double scale){
            if(Math.Abs(at.Y-cursor.Y)<Size*.13){Walk(at,"Walk",scale);return;}
            int dx=at.X-cursor.X;
            if(Math.Abs(dx)>Size*.65)Walk(new Point(at.X-Math.Sign(dx)*Size/2,cursor.Y),"Walk",scale);
            Leap(at);
        }
        void Leap(Point target){
            Point start=cursor;
            if(Math.Abs(target.X-start.X)>Size*.06)Face(target.X>start.X);
            int flight=Math.Max(26,(int)(Distance(start,target)*30/Size));
            for(int i=0;i<flight+26;i++){
                double t=Clamp((i-12.0)/flight);
                var p=Mix(start,target,Ease(t));
                p.Y-=(int)(Size*.32*4*t*(1-t));
                int f=i<12?i/2:i<flight+12?6+(int)(16*t):22+(i-flight-12)/2;
                Add("Jump",f,60,p);
            }
        }
        public void Climb(Edge edge,Rectangle area){
            Interrupt();
            bool toRight=cursor.X<(edge.Left+edge.Right)/2;
            int margin=Math.Min(Size/10,(edge.Right-edge.Left)/6);
            var end=new Point(toRight?edge.Left+margin:edge.Right-margin,edge.Y);
            var previous=Support;
            Support=null;Goal=edge;
            if(end.Y>=cursor.Y-Size*.11){Travel(end,1);return;}
            int offset=(int)(Size*(Data.Pref.Mint?.626:.57));
            int x=Math.Max(area.Left+Size*42/100,Math.Min(area.Right-Size*42/100,end.X+(toRight?-offset:offset)));
            if(previous!=null)Walk(new Point(previous.Clamp(x),cursor.Y),"Walk",1);
            if(previous!=null && Math.Abs(x-cursor.X)>Size*.16)Leap(new Point(x,cursor.Y));
            else Walk(new Point(x,cursor.Y),"Walk",1);
            Face(toRight);
            Point start=cursor;
            double height=start.Y-end.Y, pull=Math.Min(Size*.39,height*.78);
            int n=Math.Max(0,(int)Math.Round((height-pull)/(Size*.26)))*32;
            Point hang=new Point((int)(start.X+.06*(end.X-start.X)),end.Y+(int)pull);
            Point grip=new Point(hang.X,n==0?hang.Y:Math.Max(hang.Y,start.Y-Size*55/1000));
            for(int i=0;i<24;i++)Add("Reach",i,60,Mix(start,grip,Ease(i/24.0)));
            for(int i=0;i<n;i++)Add("Climb",i%32,60,Mix(grip,hang,i/(double)n));
            for(int i=0;i<30;i++){
                double t=i/29.0;
                var p=Mix(hang,end,Ease((t-.14)/.86));
                p.Y=end.Y+(int)Math.Round(pull*(1-Ease(t/.86))-Size*.023*Math.Sin(t*Math.PI));
                Add("Mount",i,60,p);
            }
        }
        public void Follow(Edge edge){
            var previous=Goal??Support;
            int dx=edge.Frame.Left-previous.Frame.Left,dy=edge.Y-previous.Y;
            bool inFlight=Goal!=null;
            Action<Sample> move=delegate(Sample f){
                var point=f.Feet;
                point.Offset(dx,dy);
                if(!inFlight)point.X=edge.Clamp(point.X);
                f.Feet=point;
            };
            move(Current);
            foreach(var item in queue)move(item);
            cursor=queue.Count==0?Feet:queue.Last().Feet;
            if(inFlight)Goal=edge;else Support=edge;
        }
        public void Fall(Point target,Edge edge){
            Interrupt();queue.Clear();Support=null;Goal=edge;
            var start=cursor=Feet;
            int n=Math.Max(4,(int)Math.Ceiling(Math.Sqrt(Math.Max(0,target.Y-start.Y)/1600.0)*60));
            for(int i=1;i<=n;i++){
                double t=i/(double)n;
                Add(Data.Pref.Mint?"Fall":"Held",(int)(13*t),60,Mix(start,target,t*t));
            }
            if(edge==null)Land();
        }
        public void Land(){
            Support=Goal;Goal=null;
            if(Data.Pref.Mint)Pose("Land");
            else for(int i=23;i<30;i++)Add("Jump",i,25,cursor);
        }
        public void Carry(Point feet,int frame){
            queue.Clear();Support=Goal=null;Sleeping=false;
            if(!Data.Pref.Mint)Add("Held",frame%40,25,feet);
            else if(frame<12)Add("Lift",frame,25,feet);
            else {
                int phase=(frame-12)%112;
                Add(phase>=80?"Squirm":"Held",phase>=80?phase-80:phase%40,25,feet);
            }
            Next();
        }
    }
}
