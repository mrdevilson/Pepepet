using System;
using System.Collections.Generic;
using System.Drawing;
using System.IO;
using System.Linq;
using System.Runtime.Serialization.Json;
using System.Text;

namespace Pepepet {
    public class Clip {
        public string name, title;
        public int frames, fps, entry, exit;
        public double speed;
    }
    public class Motif {
        public string label, action, group;
        public int kind;
    }
    public class Spot {
        public int index, left, right, y, landing;
    }
    public class Mark {
        public int kind;
        public string label, source, reason;
        public double confidence;
        public int[][][] paths;
        public Rectangle Bounds {
            get {
                var pts=paths.SelectMany(p=>p).ToArray();
                return Rectangle.FromLTRB(pts.Min(p=>p[0]),pts.Min(p=>p[1]),pts.Max(p=>p[0]),pts.Max(p=>p[1]));
            }
        }
    }
    public class World {
        public int width,height;
        public string scene;
        public List<Spot> spots=new List<Spot>(), bands=new List<Spot>();
        public List<Mark> objects=new List<Mark>();
        public int[][] proximity;
        public double Scale(Point p) {
            if(proximity==null || proximity.Length!=40)return 1;
            int row=Math.Max(0,Math.Min(39,p.Y*40/height));
            int col=Math.Max(0,Math.Min(63,p.X*64/width));
            return Math.Max(.48,Math.Min(1,.46+.34*proximity[row][col]/255.0+.24*p.Y/height));
        }
    }
    public class Preferences {
        public int Size=220, Language=1;
        public bool Mint=true, Front=true, Windows=true, Auto=true, Perspective=true;
    }
    static class Data {
        internal static readonly string Home=AppDomain.CurrentDomain.BaseDirectory;
        internal static readonly string Local=Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),"Pepepet");
        internal static readonly string PrefFile=Path.Combine(Local,"settings.json");
        internal static Dictionary<string,Clip> Clips;
        internal static Dictionary<int,Motif> Motifs;
        internal static readonly Dictionary<string,string[]> Labels=new Dictionary<string,string[]>();
        internal static readonly string[] Languages={"Русский","English","Español","简体中文","Deutsch"};
        internal static Preferences Pref=new Preferences();
        internal static readonly string[] Idle={"Idle","IdleListen","IdleDoze","IdleTail","IdlePaws"};
        internal static readonly string[][] Groups={
            new[]{"Предметы","Typing","Call","Read","Shades"},
            new[]{"В простое","Idle","IdleListen","IdleDoze","IdleTail","IdlePaws"},
            new[]{"Движение","Walk","Run","Sneak","Jump","Pounce","Roll"},
            new[]{"Игры","Ball","Mouse","Butterfly","ChaseTail","Dance"},
            new[]{"Отдых и уход","Sit","Sleep","Stretch","Knead","Wash","Scratch"},
            new[]{"Реакции","Pet","Wave","Beg","Sniff","Startle","Sneeze","Shake"},
            new[]{"Подхват и падение","Lift","Held","Squirm","Fall","Land"}
        };
        internal static readonly HashSet<string> Orange=new HashSet<string>(
            "Idle Walk Sit Wave Sleep Stretch Jump Pet Sniff Typing Call Read Shades Beg IdleListen IdleDoze IdleTail IdlePaws".Split(' '));
        internal static string Translate(string key) {
            string[] row;
            return key!=null && Labels.TryGetValue(key,out row)?row[Pref.Language]:key;
        }
        internal static string ActionFor(int kind) {
            string name=Motifs[kind].action;
            if(Pref.Mint || Orange.Contains(name))return name;
            switch(name){
                case "Knead": case "Wash":return "Pet";
                case "Pounce": case "Startle": case "Roll": case "Ball": case "Butterfly":return "Jump";
                case "Dance":return "Wave";
                default:return "Sit";
            }
        }
        internal static T Read<T>(string file) {
            using(var f=File.OpenRead(file))return (T)new DataContractJsonSerializer(typeof(T)).ReadObject(f);
        }
        internal static void Save<T>(string file,T data) {
            Directory.CreateDirectory(Path.GetDirectoryName(file));
            using(var f=File.Create(file))new DataContractJsonSerializer(typeof(T)).WriteObject(f,data);
        }
        internal static void Load(bool testing) {
            Clips=Read<Clip[]>(Path.Combine(Home,"actions.json")).ToDictionary(c=>c.name);
            Motifs=Read<Motif[]>(Path.Combine(Home,"Vision","objects.json")).ToDictionary(m=>m.kind);
            foreach(var line in File.ReadAllLines(Path.Combine(Home,"Strings.txt"),Encoding.UTF8)){
                if(line.StartsWith("#") || line.Length==0)continue;
                var row=line.Split('|');
                if(row.Length!=Languages.Length)throw new InvalidDataException(line);
                Labels.Add(row[0],row);
            }
            if(!testing && File.Exists(PrefFile)){
                try{Pref=Read<Preferences>(PrefFile)??new Preferences();}
                catch(System.Runtime.Serialization.SerializationException){Pref=new Preferences();}
            }
            if(Pref.Language<0 || Pref.Language>=Languages.Length)Pref.Language=1;
            if(!new[]{150,220,310}.Contains(Pref.Size))Pref.Size=220;
        }
        internal static string Frame(string stem,int index) {
            return Path.Combine(Home,"Frames",Pref.Mint?"Mint":"",stem+index.ToString("D3")+".png");
        }
    }
}
