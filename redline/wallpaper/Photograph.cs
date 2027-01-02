// Read only a bounded tEXt record written by src/postcard.js. Pictures stay
// with the user. The renderer receives eleven decimal numbers, never a path.
using System;
using System.Globalization;
using System.IO;
using System.Text;
using System.Text.RegularExpressions;

namespace Redline {
    internal static class Photograph {
        static readonly byte[] Png={137,80,78,71,13,10,26,10,0,0,0,13,73,72,68,82};
        static readonly double[] Lower={0,-.71,-.19,.05,.012,.055,.001,-4.3,0,-5.1,0};
        static readonly double[] Upper={6.283186,1.44,.19,17,90,16,1,4.3,1.7,5.1,1};
        static uint Word(byte[] bytes,int at) {
            return (uint)bytes[at]<<24 | (uint)bytes[at+1]<<16 | (uint)bytes[at+2]<<8 | bytes[at+3];
        }
        internal static bool Valid(string data) {
            if(String.IsNullOrEmpty(data)||data.Length>230||
               !Regex.IsMatch(data,@"\A1( -?[0-9]+\.[0-9]{7}){11}\z"))return false;
            var values=data.Split(' ');
            var n=new double[11];
            for(int i=0;i<n.Length;i++) {
                if(!Double.TryParse(values[i+1],NumberStyles.AllowDecimalPoint|NumberStyles.AllowLeadingSign,
                                     CultureInfo.InvariantCulture,out n[i])||n[i]<Lower[i]||n[i]>Upper[i])return false;
            }
            return n[6]<n[3] && n[4]/n[3]<=20.0;
        }
        internal static string Load(string file) {
            byte[] bytes;
            using(var stream=File.OpenRead(file))
            using(var reader=new BinaryReader(stream))bytes=reader.ReadBytes(320);
            if(bytes.Length<64)return null;
            for(int i=0;i<Png.Length;i++)if(bytes[i]!=Png[i])return null;
            uint size=Word(bytes,33);
            if(size<9||size>269||45L+size>bytes.Length)return null;
            int end=41+(int)size;
            const string tag="tEXtREDLINE\0";
            if(Encoding.ASCII.GetString(bytes,37,tag.Length)!=tag)return null;
            uint c=0xffffffff;
            for(int i=37;i<end;i++) {
                c^=bytes[i];
                for(int bit=0;bit<8;bit++)c=(c>>1)^((c&1)!=0?0xedb88320u:0u);
            }
            if((c^0xffffffff)!=Word(bytes,end))return null;
            string line=Encoding.ASCII.GetString(bytes,37+tag.Length,end-(37+tag.Length));
            return Valid(line)?line:null;
        }
    }

    // Only save on an explicit tray command. This does not attach the app
    // to startup or modify any Windows background setting.
    internal static class Preferences {
        static readonly CultureInfo Invariant=CultureInfo.InvariantCulture;
        static string PathName {
            get {
#if SMOKETEST
                return Path.Combine(AppDomain.CurrentDomain.BaseDirectory,"probe-settings.txt");
#else
                return Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),
#if B2
                                    "Redline","desktop-b2.txt");
#else
                                    "Redline","desktop-v1.txt");
#endif
#endif
            }
        }
        internal static bool Saved { get {return File.Exists(PathName);} }
        internal static void Store(Controller c) {
            string path=PathName;
            Directory.CreateDirectory(Path.GetDirectoryName(path));
            string line=String.Format(Invariant,"{0} {1} {2} {3} {4}",c.Lens,c.Layout,c.Profile,c.Amount,c.AutoRest?1:0);
            File.WriteAllLines(path,new string[]{line,c.Take??""},Encoding.ASCII);
        }
        internal static void Clear() {
            if(Saved)File.Delete(PathName);
        }
        internal static void Load(Controller c) {
            try{
                if(!Saved||new FileInfo(PathName).Length>512)return;
                string[] lines=File.ReadAllLines(PathName,Encoding.ASCII);
                if(lines.Length<1||!Regex.IsMatch(lines[0],@"\A[0-9] (0|1|-1) [012] (0|0\.48|0\.82|1\.19) [01]\z"))return;
                string[] fields=lines[0].Split(' ');
                c.Lens=Int32.Parse(fields[0],Invariant);
                c.Layout=Int32.Parse(fields[1],Invariant);
                c.Profile=Int32.Parse(fields[2],Invariant);
                c.Amount=Double.Parse(fields[3],Invariant);
                c.AutoRest=fields[4]=="1";
                if(lines.Length==2 && Photograph.Valid(lines[1]))c.Take=lines[1];
            }catch(IOException){}catch(UnauthorizedAccessException){}
        }
    }
}
