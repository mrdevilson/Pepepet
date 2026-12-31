using System;
using System.Drawing;
using System.IO;
using System.Linq;
using System.Windows.Forms;

namespace Pepepet {
    static class Program {
        [STAThread]
        static int Main(string[] args) {
            bool test=args.Contains("--smoke-test") || args.Contains("--test");
            try{
                Native.SetProcessDPIAware();
                Application.EnableVisualStyles();
                Application.SetCompatibleTextRenderingDefault(false);
                Application.SetUnhandledExceptionMode(UnhandledExceptionMode.ThrowException);
                Data.Load(test);
                if(test){
                    Pet.Check(args.Contains("--test"));
                    File.WriteAllText(Path.Combine(Data.Home,"test-result.txt"),"Windows desktop and animation checks passed.");
                } else Application.Run(new Pet(false));
                return 0;
            } catch(Exception ex){
                if(test)File.WriteAllText(Path.Combine(Data.Home,"test-result.txt"),ex.ToString());
                else MessageBox.Show(ex.Message,"Pepepet",MessageBoxButtons.OK,MessageBoxIcon.Error);
                return 1;
            }
        }
    }

    sealed partial class Pet {
        static void CheckThat(bool condition,string message){
            if(!condition)throw new Exception(message);
        }
        internal static void Check(bool full){
            CheckThat(Data.Clips.Count==41 && Data.Motifs.Count==160,"Invalid catalogs");
            var screen=Screen.PrimaryScreen.WorkingArea;
            using(var window=new Form{StartPosition=FormStartPosition.Manual,Text="Pepepet ledge test",
                    Bounds=new Rectangle(screen.X+100,screen.Y+screen.Height/2,450,160)})
            using(var cat=new Pet(true)){
                window.Show();cat.Show();Application.DoEvents();
                foreach(bool mint in new[]{true,false}){
                    Data.Pref.Mint=mint;
                    for(int i=0;i<Data.Languages.Length;i++){
                        Data.Pref.Language=i;
                        using(var menu=cat.BuildMenu()){
                            CheckThat(menu.Items.Count==10,"Menu layout");
                            var groups=((ToolStripMenuItem)menu.Items[2]).DropDownItems.Cast<ToolStripMenuItem>();
                            CheckThat(groups.Sum(g=>g.DropDownItems.Count)==(mint?38:18),"Animation count");
                        }
                    }
                    cat.DrawPet();
                    var edges=Native.Ledges(screen,220,window.Handle);
                    CheckThat(edges.Count==1,"No test ledge");
                    var edge=edges[0];
                    var m=new Motion(new Point(screen.Left+60,screen.Bottom));
                    Action drain=delegate{
                        int n=0;
                        while(m.Busy){
                            var before=m.Feet;m.Next();
                            var f=m.Current;
                            CheckThat(++n<10000 && Motion.Distance(before,m.Feet)<Math.Max(35,screen.Height/30),"Discontinuous "+f.Stem);
                            CheckThat(f.Index>=0 && f.Index<300,"Frame index");
                            if(full)CheckThat(File.Exists(Data.Frame(f.Stem,f.Index)),f.Stem+" "+f.Index);
                        }
                    };
                    m.Climb(edge,screen);drain();m.Land();drain();
                    CheckThat(m.Support==edge && m.Feet.Y==edge.Y,"Mount");
                    window.Left+=15;Application.DoEvents();
                    var newEdge=Native.Ledges(screen,220,window.Handle).First();
                    int x=m.Feet.X;m.Follow(newEdge);
                    CheckThat(m.Feet.X==x+15,"Moving ledge");
                    window.Hide();Application.DoEvents();
                    CheckThat(!Native.Ledges(screen,220,window.Handle).Any(),"Invisible window");
                    m.Fall(new Point(m.Feet.X,screen.Bottom),null);drain();
                    CheckThat(m.Support==null && m.Feet.Y==screen.Bottom,"Fall");
                    window.Show();Application.DoEvents();
                    foreach(var name in Data.Groups.SelectMany(g=>g.Skip(1)).Where(k=>mint || Data.Orange.Contains(k))){
                        m.Interrupt();
                        if(Data.Clips[name].speed>0)m.Walk(new Point(m.Feet.X+155,m.Feet.Y),name,1);
                        else m.Pose(name);
                        drain();
                    }
                    CheckThat(Data.ActionFor(84)=="Read" && Data.ActionFor(77)=="Call","Object reactions");
                    for(int f=0;f<130;f++){
                        m.Carry(new Point(320,350),f);
                        if(full)CheckThat(File.Exists(Data.Frame(m.Current.Stem,m.Current.Index)),"Carry");
                    }
                    if(full){
                        string dir=Path.GetDirectoryName(Data.Frame("Idle",0));
                        foreach(string file in Directory.GetFiles(dir,"*.png"))
                            using(var image=new Bitmap(file))CheckThat(image.Width==448 && image.Height==448,"Image size");
                    }
                }
                // Exercise localized paths and a real, on-disk map round trip.
                string testFile=Path.Combine(Data.Home,"test-map.json");
                try {
                    var drawing=new Drawing{Points={new Point(150,180),new Point(340,230)}};
                    drawing.Tags.Add(new Mark{kind=84,label="Книга",paths=new[]{new[]{new[]{110,145},new[]{240,278}}}});
                    Data.Save(testFile,drawing);
                    var saved=Data.Read<Drawing>(testFile);
                    CheckThat(saved.Points[1].Y==230 && saved.Tags[0].Bounds.Width==130,"Map round trip");
                    using(var editor=new Wallpaper(screen,"")){
                        editor.Marks=saved;
                        CheckThat(editor.Next(editor.ScreenPoint(saved.Points[0]),new Random())==saved.Points[1],"Path");
                        using(var form=new MapEditor(editor)){form.Show();Application.DoEvents();form.Close();}
                    }
                } finally {if(File.Exists(testFile))File.Delete(testFile);}
                cat.Close();window.Close();
            }
        }
    }
}
