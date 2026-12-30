// Everything the app does to the game folder. No window here: Janela.cs shows it, and the tests drive it from the command line.
using System;
using System.Diagnostics;
using System.IO;
using System.IO.Compression;
using System.Net;
using System.Security.Cryptography;
using System.Text;

namespace RefugePtBr
{
    /// <summary>A problem the player can read.</summary>
    class Aviso : Exception { public Aviso(string m) : base(m) { } }

    /// <summary>One version: its number, and the sum of each file.</summary>
    class Pacote
    {
        public Version Versao = new Version(0, 0, 0), App = new Version(0, 0, 0), Programa = new Version(0, 0, 0);        // App: the oldest app that can install it; Programa: the app of that version
        public string Modulo = "", Textos = "", Notas = "", Pontos = "", Conquistas = "", ConquistasDe = "", Texto = "", Zip = "";        // Zip: the sum of the package in Releases, from programa.txt

        public static Pacote Ler(string texto)
        {
            var p = new Pacote { Texto = texto };
            foreach (var linha in texto.Split('\n'))
            {
                int i = linha.IndexOf('='); if (i < 1) continue;
                string k = linha.Substring(0, i).Trim(), v = linha.Substring(i + 1).Trim();
                if (k == "versao") p.Versao = new Version(v);
                else if (k == "app") p.App = new Version(v);
                else if (k == "programa") p.Programa = new Version(v);
                else if (k == "modulo") p.Modulo = v.ToLowerInvariant();
                else if (k == "textos") p.Textos = v.ToLowerInvariant();
                else if (k == "conquistas") p.Conquistas = v.ToLowerInvariant();
                else if (k == "conquistas_de") p.ConquistasDe = v.ToLowerInvariant();
                else if (k == "pontos") p.Pontos = v;
                else if (k == "notas") p.Notas = v;
            }
            if (p.Modulo.Length != 64 || p.Textos.Length != 64) throw new FormatException("manifest");
            return p;
        }
    }

    static class Nucleo
    {
        public const string Site = "https://github.com/Balziere44/refuge-ptbr";
#if TESTE
        public static string Origem = Environment.GetEnvironmentVariable("REFUGE_PTBR_ORIGEM") ?? "";
        static string Zips { get { return Origem; } }
#else
        const string Origem = "https://raw.githubusercontent.com/Balziere44/refuge-ptbr/main/dist/", Zips = Site + "/releases/download/";
#endif
        public const string Zip = "Refuge-PT-BR.zip", Exe = "Refuge PT-BR.exe";
        const string Conquistas = "achievement_list_EN.lub";
        /// <summary>Public half of the key that signs every update. The private half never leaves the author's machine.</summary>
#if TESTE
        static readonly string Chave = Environment.GetEnvironmentVariable("REFUGE_PTBR_CHAVE") ?? ChaveReal;
#else
        const string Chave = ChaveReal;
#endif
        const string ChaveReal = "<RSAKeyValue><Modulus>0P2bc3e3512lioe2bmiVETRao3UL/sNvYG75rGD84K7fKWQ2PEm7ybp2gF/NhfW3LjUXhELI1qmBYxb+dv9fbl4jEmp88aZeIcvnmJhNDuD/M/tpYqoyxZixniTWdju+GQVNghL4244lWnJzRqCZkQ5JHHtXgZd7TuIy+z1lr8ArIRUatgphOJ7xuVsFmlal+DaE+GIRiMAZJXi2y2Ud5uy0Hx83QakOg87bTIZFOPJhdqWKYU9iZ2FoTmZZKd7ArU1wR2dJUtGDiLufQgf7KjLVCvBbzZHT8+kc5Nzsikbx/tQuW0M1zogFw9bqYYDNk0Hx5I+NP/mCL9bO24i+1njpv2TlJaX17/S78AGawdzzo1of6PjLgWHcQNNEExlIXEwLW69IQWDTe8S3cuWV6TgCk2UPAVh6smwVAJB6CNkOpV5+Q4PiYST3VJxLeUUbqTbam+TWF4wMwPjFHrH0SrGnpVoxm9EFXh/1rmogx079aYmxKSR93cshInKuVhUR</Modulus><Exponent>AQAB</Exponent></RSAKeyValue>";

        // ---- the game folder

        public static bool EhPastaDoJogo(string p) { return p != null && File.Exists(Path.Combine(p, "PRM.exe")) && Directory.Exists(Path.Combine(p, "System")); }
        static string Asi(string p) { return Path.Combine(p, "ptbr.asi"); }                  // on: the game loads it from here
        static string Guardado(string p) { return Path.Combine(Pasta(p), "ptbr.asi"); }      // off: where the zip brings it and where Remover puts it back
        static string Prontas(string p) { return Path.Combine(Pasta(p), "conquistas.dat"); }
        static string Pasta(string p) { return Path.Combine(p, "PTBR"); }
        static string Textos(string p) { return Path.Combine(Pasta(p), "textos.dat"); }
        static string Marca(string p) { return Path.Combine(Pasta(p), "versao.txt"); }

        /// <summary>What the folder PTBR holds, or null when the player did not extract all of the zip.</summary>
        public static Pacote NaPasta(string p)
        {
            try { return File.Exists(Textos(p)) && (File.Exists(Asi(p)) || File.Exists(Guardado(p))) ? Pacote.Ler(File.ReadAllText(Marca(p))) : null; }
            catch (Exception) { return null; }
        }

        /// <summary>The version that is on, or null. "inteira" is false when a file is missing or is not the one of that version.</summary>
        public static Version Instalada(string p, out bool inteira)
        {
            inteira = false; if (!File.Exists(Asi(p))) return null;
            var m = NaPasta(p); if (m == null) return new Version(0, 0, 0);
            inteira = !File.Exists(Guardado(p)) && Sha(File.ReadAllBytes(Asi(p))) == m.Modulo && Sha(File.ReadAllBytes(Textos(p))) == m.Textos;
            return m.Versao;
        }

        public static void ExigirJogoFechado(string p)
        {
            string exe = Path.GetFullPath(Path.Combine(p, "PRM.exe"));
            foreach (var x in Process.GetProcessesByName("PRM"))
            {
                string onde = null;
                try { onde = x.MainModule.FileName; } catch (Exception) { }        // running as administrator: assume it is this one
                if (onde == null || string.Equals(onde, exe, StringComparison.OrdinalIgnoreCase)) throw new Aviso("O jogo está aberto. Feche o jogo e tente de novo.");
            }
        }

        // ---- what is published

        /// <summary>The newest version on GitHub, or null without internet.</summary>
        public static Pacote Publicado()
        {
            try
            {
                string t = "?t=" + DateTime.UtcNow.Ticks; byte[] m = Baixar("versao.txt" + t);
                if (!Assinado(m, Baixar("versao.sig" + t))) return null;
                var p = Pacote.Ler(Encoding.UTF8.GetString(m));
                try
                {
                    byte[] z = Baixar("programa.txt" + t); var l = Encoding.UTF8.GetString(z).Split('\n');              // "programa=<version>", "zip=<sum>"
                    if (Assinado(z, Baixar("programa.sig" + t)) && l[0] == "programa=" + p.Versao && l[1].StartsWith("zip=") && l[1].Length == 68) p.Zip = l[1].Substring(4);
                }
                catch (Exception) { }                                                                                     // no package: the texts still update
                return p;
            }
            catch (Exception) { return null; }
        }

        static bool Assinado(byte[] texto, byte[] assinatura)
        {
            using (var r = new RSACryptoServiceProvider()) { r.PersistKeyInCsp = false; r.FromXmlString(Chave); return r.VerifyData(texto, "SHA256", assinatura); }
        }

        static byte[] Tudo(Stream s) { using (var m = new MemoryStream()) { s.CopyTo(m); return m.ToArray(); } }

        static byte[] Baixar(string arquivo) { return BaixarDe(Origem + arquivo); }

        static byte[] BaixarDe(string url)
        {
            ServicePointManager.SecurityProtocol = (SecurityProtocolType)3072;      // TLS 1.2, which .NET 4 does not name
            var r = (HttpWebRequest)WebRequest.Create(url);
            r.UserAgent = "refuge-ptbr"; r.Timeout = r.ReadWriteTimeout = 15000;
            using (var a = r.GetResponse()) using (var s = a.GetResponseStream()) return Tudo(s);
        }

        static byte[] Abrir(byte[] gz) { using (var g = new GZipStream(new MemoryStream(gz), CompressionMode.Decompress)) return Tudo(g); }

        static string Sha(byte[] b)
        {
            using (var h = SHA256.Create()) return BitConverter.ToString(h.ComputeHash(b)).Replace("-", "").ToLowerInvariant();
        }

        // ---- turn on, update, turn off. Most updates are only texts. One with another module or app brings the zip of Releases, and only the one whose sum is signed.

        /// <summary>True when the zip was extracted at "de", away from the game, and the game at "p" has no translation, an older one or a broken one.</summary>
        public static bool Traz(string de, string p)
        {
            if (string.Equals(Path.GetFullPath(de).TrimEnd('\\'), Path.GetFullPath(p).TrimEnd('\\'), StringComparison.OrdinalIgnoreCase) || !File.Exists(Guardado(de))) return false;
            Pacote la = NaPasta(de), tem = NaPasta(p); if (la == null || tem == null || la.Versao != tem.Versao) return la != null && (tem == null || la.Versao > tem.Versao);
            bool inteira; return Instalada(p, out inteira) != null && !inteira;
        }

        /// <summary>Copies the folder PTBR of the zip into the game folder, what the player would do by hand. The mark goes last: without it the folder does not count.</summary>
        static void Trazer(string de, string p)
        {
            var la = NaPasta(de);
            if (Sha(File.ReadAllBytes(Guardado(de))) != la.Modulo || Sha(File.ReadAllBytes(Textos(de))) != la.Textos || !File.Exists(Prontas(de))) throw new Aviso("Os arquivos do zip não estão inteiros. Baixe e extraia de novo.");
            Directory.CreateDirectory(Pasta(p));
            foreach (var f in new[] { "capa.png", "conquistas.dat", "textos.dat", "ptbr.asi", "versao.txt" })
            {
                string a = Path.Combine(Pasta(de), f), b = Path.Combine(Pasta(p), f); if (!File.Exists(a)) continue;
                if (File.Exists(b)) File.SetAttributes(b, FileAttributes.Normal);
                File.Copy(a, b, true);
            }
        }

        /// <summary>The game folder this app was used with, when the app stays somewhere else.</summary>
        public static string Lembrada(string de) { try { return File.ReadAllText(Path.Combine(Pasta(de), "jogo.txt")).Trim(); } catch (Exception) { return null; } }
        public static void Lembrar(string de, string p) { try { File.WriteAllText(Path.Combine(Pasta(de), "jogo.txt"), p); } catch (Exception) { } }

        /// <summary>Turns the translation on, with the texts of "novo" when it is newer. "de" is where the zip was extracted. Returns the version that is on.</summary>
        public static Version Instalar(string p, string de, Pacote novo, Action<string> diz)
        {
            if (!EhPastaDoJogo(p)) throw new Aviso("Não achei o jogo nesta pasta.");
            ExigirJogoFechado(p);
            if (Traz(de, p)) { diz("Copiando para a pasta do jogo..."); Trazer(de, p); }
            var tem = NaPasta(p); string modulo = File.Exists(Guardado(p)) ? Guardado(p) : Asi(p);
            if (tem == null) throw new Aviso("Falta a pasta PTBR. Extraia o zip inteiro na pasta do jogo: o aplicativo e a pasta PTBR ficam juntos, ao lado do PRM.exe. Se a pasta está aí, o antivírus pode ter apagado o ptbr.asi.");
            bool cortado = Sha(File.ReadAllBytes(Textos(p))) != tem.Textos;
            if (novo != null && (novo.Versao > tem.Versao || (cortado && novo.Versao == tem.Versao)) && !PedeZip(p, novo))
            {
                diz("Baixando a atualização..."); byte[] textos, conquistas; string v = novo.Versao + "/";
                try
                {
                    textos = Abrir(Baixar(v + "textos.gz")); conquistas = Abrir(Baixar(v + "conquistas.gz"));
                    if (Sha(textos) != novo.Textos || Sha(conquistas) != novo.Conquistas) throw new InvalidDataException("arquivo incompleto");
                }
                catch (Exception e)
                {
                    if (e is UnauthorizedAccessException) throw;
                    throw new Aviso("Não consegui baixar a atualização agora. Confira a internet e tente de novo. (" + e.Message + ")");
                }
                Gravar(Textos(p), textos); Gravar(Prontas(p), conquistas); Gravar(Marca(p), Encoding.UTF8.GetBytes(novo.Texto)); tem = novo;
            }
            if (Sha(File.ReadAllBytes(modulo)) != tem.Modulo || Sha(File.ReadAllBytes(Textos(p))) != tem.Textos) throw new Aviso("Os arquivos da pasta PTBR não estão inteiros. Baixe o zip de novo e extraia na pasta do jogo, por cima.");
            diz("Instalando...");
            Conquistar(p, tem);
            if (modulo != Asi(p)) { if (File.Exists(Asi(p))) File.Delete(Asi(p)); File.Move(modulo, Asi(p)); }
            return tem.Versao;
        }

        /// <summary>True when a published version needs a new zip, because its module is another one or it asks for a newer app.</summary>
        public static bool PedeZip(string p, Pacote novo)
        {
            var tem = NaPasta(p); return tem != null && novo != null && novo.Versao > tem.Versao && (novo.Modulo != tem.Modulo || novo.App > Eu);
        }

        static readonly Version Eu = System.Reflection.Assembly.GetExecutingAssembly().GetName().Version;

        /// <summary>True when this app can bring that new package by itself: it is published, signed, and has another module or a newer app.</summary>
        public static bool Troca(string p, Pacote novo) { return novo != null && novo.Zip != "" && (novo.Programa > Eu || PedeZip(p, novo)); }

        /// <summary>Downloads the package from Releases, checks its sum against the signed one, and puts it where this app is: the folder PTBR and the app itself.
        /// Then the new app opens and installs. Until the last step the old app is whole, and it comes back if the new one cannot be written.</summary>
        public static void Trocar(string de, string exe, string p, Pacote novo, Action<string> diz)
        {
            ExigirJogoFechado(p); diz("Baixando a versão nova..."); byte[] zip; var a = new System.Collections.Generic.Dictionary<string, byte[]>();
            try { zip = BaixarDe(Zips + "v" + novo.Versao + "/" + Zip); }
            catch (Exception e) { throw new Aviso("Não consegui baixar a versão nova agora. Confira a internet e tente de novo. (" + e.Message + ")"); }
            if (Sha(zip) != novo.Zip) throw new Aviso("O pacote baixado não é o original, então não usei. Tente de novo daqui a pouco.");
            using (var z = new ZipArchive(new MemoryStream(zip)))
                foreach (var n in new[] { Exe, "PTBR/capa.png", "PTBR/conquistas.dat", "PTBR/textos.dat", "PTBR/ptbr.asi", "PTBR/versao.txt" }) using (var s = z.GetEntry(n).Open()) a[n] = Tudo(s);
            if (Encoding.UTF8.GetString(a["PTBR/versao.txt"]) != novo.Texto) throw new Aviso("O pacote baixado não é o desta versão. Tente de novo daqui a pouco.");
            diz("Trocando o aplicativo..."); Directory.CreateDirectory(Pasta(de));
            foreach (var x in a) if (x.Key != Exe) Gravar(Path.Combine(de, x.Key.Replace('/', '\\')), x.Value);
            string antigo = exe + Antigo; if (File.Exists(antigo)) File.Delete(antigo);
            File.Move(exe, antigo);                                                                                       // Windows lets a running program change its name, not its content
            try { File.WriteAllBytes(exe, a[Exe]); }
            catch (Exception) { if (File.Exists(exe)) File.Delete(exe); File.Move(antigo, exe); throw; }
        }

        const string Antigo = ".antigo";
        /// <summary>The app that was replaced, once it has closed.</summary>
        public static void Limpar(string exe)
        {
            for (int i = 0; i < 20 && File.Exists(exe + Antigo); i++) { try { File.Delete(exe + Antigo); } catch (Exception) { System.Threading.Thread.Sleep(500); } }
        }

        /// <summary>The game reads the achievements before it loads the module, so the ready file goes in now, when the game has
        /// the English one it was made from. After a patch that changed that file, the module does it by itself on the next start.</summary>
        static void Conquistar(string p, Pacote pacote)
        {
            string atual = Path.Combine(p, "System", Conquistas), original = Path.Combine(Pasta(p), Conquistas);
            if (!File.Exists(atual) || !File.Exists(Prontas(p))) return;
            byte[] b = File.ReadAllBytes(Traduzido(atual) && File.Exists(original) ? original : atual);
            byte[] prontas = File.ReadAllBytes(Prontas(p));
            if (Sha(b) != pacote.ConquistasDe || Sha(prontas) != pacote.Conquistas) { File.SetAttributes(atual, FileAttributes.Normal); return; }
            Gravar(original, b); Gravar(atual, prontas);
        }

        /// <summary>Writes over the file. Writing a copy beside it, deleting the old one and renaming is what ransomware does, and Kaspersky stops
        /// the program for it. A write cut in half shows in the sum: texts are downloaded again, the rest comes back from the zip.</summary>
        static void Gravar(string destino, byte[] b)
        {
            if (File.Exists(destino)) File.SetAttributes(destino, FileAttributes.Normal);
            File.WriteAllBytes(destino, b);
        }

        public static void Remover(string p, Action<string> diz)
        {
            if (!EhPastaDoJogo(p)) throw new Aviso("Não achei o jogo nesta pasta.");
            ExigirJogoFechado(p);
            diz("Removendo...");
            string original = Path.Combine(Pasta(p), Conquistas), atual = Path.Combine(p, "System", Conquistas);
            if (File.Exists(original) && File.Exists(atual) && Traduzido(atual)) Gravar(atual, File.ReadAllBytes(original));     // a newer file from a patch stays as it is
            if (File.Exists(atual) && Traduzido(atual)) throw new Aviso("Não consegui devolver as conquistas em inglês. Nada mais foi removido.");
            if (File.Exists(original)) File.Delete(original);
            if (!File.Exists(Asi(p))) return;
            if (File.Exists(Guardado(p))) File.Delete(Asi(p)); else { Directory.CreateDirectory(Pasta(p)); File.Move(Asi(p), Guardado(p)); }
        }

        static bool Traduzido(string f)
        {
            var b = File.ReadAllBytes(f); int n = Math.Min(b.Length, 17);
            return Encoding.ASCII.GetString(b, b.Length - n, n).StartsWith("\n--PTBR ");
        }

        /// <summary>False when a patch changed the game's executable and the module in the folder does not know it yet.</summary>
        public static bool Compativel(string p)
        {
            string pontos; try { pontos = Pacote.Ler(File.ReadAllText(Marca(p))).Pontos; } catch (Exception) { return true; }
            byte[] b; using (var f = new FileStream(Path.Combine(p, "PRM.exe"), FileMode.Open, FileAccess.Read, FileShare.ReadWrite | FileShare.Delete)) b = Tudo(f);
            try
            {
                int pe = BitConverter.ToInt32(b, 0x3c), n = BitConverter.ToUInt16(b, pe + 6), sec = pe + 24 + BitConverter.ToUInt16(b, pe + 20);
                foreach (var ponto in pontos.Split(','))                          // rva:bytes, with .. for a byte that may change
                {
                    if (ponto == "") continue;
                    var x = ponto.Split(':'); long rva = Convert.ToInt64(x[0], 16); bool achou = false;
                    for (int i = 0; i < n && !achou; i++)
                    {
                        long d = rva - BitConverter.ToUInt32(b, sec + 40 * i + 12); if (d < 0 || d >= BitConverter.ToUInt32(b, sec + 40 * i + 16)) continue;
                        long em = BitConverter.ToUInt32(b, sec + 40 * i + 20) + d; achou = true;
                        for (int j = 0; j < x[1].Length / 2; j++) { string h = x[1].Substring(2 * j, 2); if (h != ".." && b[em + j] != Convert.ToByte(h, 16)) return false; }
                    }
                    if (!achou) return false;
                }
                return true;
            }
            catch (Exception) { return false; }
        }

        /// <summary>Opens the game the way the player always does: through the patcher.</summary>
        public static void Jogar(string p)
        {
            string exe = Path.Combine(p, "_RefugePatcher.exe");
            if (!File.Exists(exe)) throw new Aviso("Não achei o _RefugePatcher.exe nesta pasta.");
            Process.Start(new ProcessStartInfo(exe) { WorkingDirectory = p, UseShellExecute = true });
        }
    }
}
