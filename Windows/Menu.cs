using System;
using System.Drawing;
using System.IO;
using System.Linq;
using System.Threading.Tasks;
using System.Windows.Forms;

namespace Pepepet {
    sealed partial class Pet {
        void EnsureMap(bool force){
            if(testing || (wallpaper!=null && wallpaper.Busy))return;
            if(!force && Now-lastMapCheck<10)return;
            lastMapCheck=Now;
            string path=Native.Wallpaper();
            if(!force && wallpaper!=null && wallpaper.FileName==path)return;
            if(wallpaper!=null)wallpaper.Dispose();
            try{wallpaper=new Wallpaper(desktop,path);}
            catch(ArgumentException){wallpaper=new Wallpaper(desktop,"");}
            catch(IOException){wallpaper=new Wallpaper(desktop,"");}
            catch(UnauthorizedAccessException){wallpaper=new Wallpaper(desktop,"");}
            catch(OutOfMemoryException){wallpaper=new Wallpaper(desktop,"");} // GDI+ also reports this for unsupported formats
            var active=wallpaper;
            if(!Wallpaper.Available || !File.Exists(active.FileName))return;
            active.Busy=true;
            int size=prefs.Size;
            Task.Run(()=>active.Analyze(size)).ContinueWith(task=>{
                active.Busy=false;
                if(task.IsFaulted){System.Diagnostics.Debug.WriteLine(task.Exception);active.Failed=true;}
                else active.Map=task.Result;
                if(closing)active.Dispose();
            },TaskScheduler.FromCurrentSynchronizationContext());
        }
        void EditMap(){
            EnsureMap(false);
            if(wallpaper==null)return;
            paused=true;
            try{
                using(var dialog=new MapEditor(wallpaper)){
                    if(dialog.ShowDialog()==DialogResult.OK){
                        motion.Interrupt();motion.Support=null;idleCycles=0;
                        Point? destination=dialog.Destination;
                        manual=destination.HasValue;
                        if(manual)motion.Travel(destination.Value,scale);
                        else Fall(IntPtr.Zero);
                    }
                }
            } finally {paused=false;}
        }
        bool Visit(Mark obj,bool automatic) {
            if(wallpaper==null || motion.Goal!=null)return false;
            var feet=motion.Feet;
            var bounds=obj.Bounds;
            var target=wallpaper.ScreenPoint(new Point(bounds.Left+bounds.Width/2,bounds.Bottom));
            string action=Data.ActionFor(obj.kind);
            int d=prefs.Size;
            var nearby=bounds;nearby.Inflate(d/2,d/2);
            if(automatic && (action=="Sleep" || (manual && !nearby.Contains(wallpaper.Pixel(feet)))))return false;
            var work=Screen.PrimaryScreen.WorkingArea;
            int x=target.X+(target.X>feet.X?-d:d)/4;
            x=Math.Max(work.Left+d/2,Math.Min(work.Right-d/2,x));
            var best=new Point(x,work.Bottom);
            if(nearby.Contains(wallpaper.Pixel(feet)) && motion.Support==null)best=feet;
            else {
                double gap=Math.Abs(target.Y-best.Y);
                int own=wallpaper.Map.objects.IndexOf(obj);
                foreach(var s in wallpaper.Map.spots.Concat(wallpaper.Map.bands)){
                    int left=desktop.Left+s.left,right=desktop.Left+s.right;
                    var q=new Point(Math.Max(left,Math.Min(right,x)),desktop.Top+s.y);
                    if(own>=0 && s.index==own){best=wallpaper.ScreenPoint(new Point(s.landing,s.y));gap=0;break;}
                    double distance=Motion.Distance(q,target);
                    if(distance<gap){gap=distance;best=q;}
                }
                if(gap>d*.94)return false;
                manual=false;
            }
            lastReaction=Now;
            motion.Interrupt();motion.Support=null;idleCycles=0;
            motion.Travel(best,scale);
            Perform(action);
            return true;
        }
        bool ReactNearby(bool click) {
            if(wallpaper==null || motion.Support!=null || motion.Goal!=null || !desktop.Contains(motion.Feet))return false;
            if(!click && Now-lastReaction<55)return false;
            var pix=wallpaper.Pixel(motion.Feet);
            foreach(var mark in wallpaper.Objects.Where(m=>m.source!="region" || m.confidence>=.62)
                    .OrderBy(m=>Motion.Distance(m.Bounds.Location,pix)+(m.source=="manual"?0:prefs.Size*.5)))
                if(Visit(mark,true))return true;
            return false;
        }
        static ToolStripMenuItem Item(ToolStripItemCollection parent,string title,Action run=null,bool check=false) {
            var item=new ToolStripMenuItem(title){Checked=check};
            if(run!=null)item.Click+=delegate{run();};
            parent.Add(item);return item;
        }
        void ChangePet(bool mint){
            prefs.Mint=mint;idleCycles=0;carry=0;
            var edge=motion.Support;
            bool mid=motion.Goal!=null;
            motion.Reset(motion.Feet);motion.Support=edge;
            if(mid)Fall(IntPtr.Zero);
            else Rest();
            drawn=null;
        }
        void ChangeLayer(bool front){
            prefs.Front=front;TopMost=front;
            Native.Layer(Handle,front);RefreshEdges();
        }
        ContextMenuStrip BuildMenu(){
            var menu=new ContextMenuStrip();
            var root=menu.Items;
            var pets=Item(root,T("Питомец")).DropDownItems;
            Item(pets,T("Пирожок · рыжий кот"),()=>ChangePet(false),!prefs.Mint);
            Item(pets,T("Мята · кот-лягушка"),()=>ChangePet(true),prefs.Mint);
            var sizes=Item(root,T("Размер")).DropDownItems;
            foreach(int size in new[]{150,220,310}){
                Item(sizes,size.ToString(),delegate{
                    prefs.Size=size;drawn=null;RefreshEdges();
                    if(motion.Support==null && motion.Goal==null && !motion.Sleeping){
                        var p=motion.Feet;var area=Area;
                        p.X=Math.Max(area.Left+size/2,Math.Min(area.Right-size/2,p.X));
                        motion.Reset(p);
                    }
                },size==prefs.Size);
            }
            var animations=Item(root,T("Анимации")).DropDownItems;
            foreach(var group in Data.Groups){
                var actions=group.Skip(1).Where(s=>prefs.Mint || Data.Orange.Contains(s)).ToList();
                if(actions.Count==0)continue;
                var section=Item(animations,T(group[0])).DropDownItems;
                foreach(string name in actions)
                    Item(section,T(Data.Clips[name].title),()=>Command(name),motion.Current.Stem==name);
            }
            var objects=Item(root,T("Предметы на обоях")).DropDownItems;
            Item(objects,T("Открыть карту и отметить предмет…"),EditMap);
            if(wallpaper!=null){
                if(wallpaper.Busy)Item(objects,T("Анализ…")).Enabled=false;
                if(wallpaper.Failed)Item(objects,T("Нет данных")).Enabled=false;
                foreach(var mark in wallpaper.Objects){
                    string label=T(mark.label)+" · "+T(Data.Clips[Data.ActionFor(mark.kind)].title);
                    Item(objects,label,delegate{
                        if(!Visit(mark,false))MessageBox.Show(T("Для действия укажите место рядом с предметом и нажмите на его название."),"Pepepet");
                    });
                }
            }
            var windows=Item(root,T("Окна")).DropDownItems;
            Item(windows,T("Ходить по окнам"),delegate{prefs.Windows=!prefs.Windows;RefreshEdges();},prefs.Windows).Enabled=prefs.Front;
            if(motion.Support!=null)Item(windows,T("Спрыгнуть с окна"),()=>Fall(motion.Support.Handle));
            bool can=tracking && edges.Any(e=>motion.Support==null || e.Handle!=motion.Support.Handle);
            Item(windows,T(can?"Забраться на окно":"Нет места над окном"),delegate{Climb();}).Enabled=can;
            root.Add(new ToolStripSeparator());
            Item(root,T("Самостоятельные действия"),delegate{
                prefs.Auto=!prefs.Auto;
                if(!prefs.Auto && motion.Goal==null && !motion.Sleeping){motion.Interrupt();Rest();}
            },prefs.Auto).ToolTipText=T("Если отключить, останутся прогулки и реакции на предметы.");
            var settings=Item(root,T("Настройки")).DropDownItems;
            var languages=Item(settings,T("Язык")).DropDownItems;
            for(int i=0;i<Data.Languages.Length;i++){
                int index=i;
                Item(languages,Data.Languages[index],()=>prefs.Language=index,index==prefs.Language);
            }
            settings.Add(new ToolStripSeparator());
            Item(settings,T("Поверх окон"),()=>ChangeLayer(true),prefs.Front);
            Item(settings,T("На рабочем столе"),()=>ChangeLayer(false),!prefs.Front);
            Item(settings,T("Перспектива"),()=>prefs.Perspective=!prefs.Perspective,prefs.Perspective);
            Item(settings,T("Зрение · карта обоев…"),EditMap);
            if(Wallpaper.Available)Item(settings,T("Анализировать заново"),()=>EnsureMap(true));
            root.Add(new ToolStripSeparator());
            Item(root,T("Закрыть Pepepet"),Close);
            return menu;
        }
        void ShowMenu(){
            if(paused || closing)return;
            RefreshEdges();EnsureMap(false);
            var menu=BuildMenu();paused=true;
            menu.Closed+=delegate{
                paused=false;
                if(!closing)BeginInvoke((Action)delegate{
                    Data.Save(Data.PrefFile,prefs);
                    menu.Dispose();
                });
            };
            menu.Show(Cursor.Position);
        }
    }
}
