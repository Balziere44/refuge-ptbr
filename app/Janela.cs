using System;
using System.ComponentModel;
using System.Drawing;
using System.Drawing.Drawing2D;
using System.IO;
using System.Reflection;
using System.Threading;
using System.Windows.Forms;

[assembly: AssemblyTitle("Refuge PT-BR")]
[assembly: AssemblyDescription("Instala, atualiza e remove a tradução do Refuge para português")]
[assembly: AssemblyProduct("Refuge PT-BR")]
[assembly: AssemblyCompany("Balziere")]
[assembly: AssemblyVersion("1.0.5.0")]
[assembly: AssemblyFileVersion("1.0.5.0")]

namespace RefugePtBr
{
    static class Programa
    {
        [STAThread]
        static int Main(string[] args)
        {
#if TESTE
            if (args.Length == 1 && args[0] == "-") return Comandos();
#endif
            Application.EnableVisualStyles();
            Application.SetCompatibleTextRenderingDefault(false);
            Application.Run(new Janela(args.Length > 0 ? args[0] : null, args.Length > 1 ? args[1] : null));
            return 0;
        }

#if TESTE
        // teste.exe -: one "command TAB folder TAB origin" per line of the standard input, one answer per line
        static int Comandos()
        {
            var e = new StreamReader(Console.OpenStandardInput(), System.Text.Encoding.UTF8); var o = new StreamWriter(Console.OpenStandardOutput(), new System.Text.UTF8Encoding(false)); string l;
            while ((l = e.ReadLine()) != null)
            {
                var a = l.Split('\t'); string p = a[1], saida = ""; int r = 0; Nucleo.Origem = a[2];
                try
                {
                    if (a[0] == "instalar") saida = "" + Nucleo.Instalar(p, a.Length > 3 ? a[3] : p, Nucleo.Publicado(), (x) => { });
                    else if (a[0] == "trocar") { var n = Nucleo.Publicado(); if (Nucleo.Troca(a[3], n)) { Nucleo.Trocar(a[3], Path.Combine(a[3], Nucleo.Exe), p, n, (x) => { }); saida = "trocado"; } }
                    else if (a[0] == "remover") Nucleo.Remover(p, (x) => { });
                    bool inteira; var v = Nucleo.Instalada(p, out inteira);
                    saida += " | versao " + v + " inteira " + inteira + (v != null && inteira ? " compativel " + Nucleo.Compativel(p) : "");
                }
                catch (Aviso x) { r = 2; saida = "AVISO " + x.Message; }
                catch (Exception x) { r = 3; saida = "ERRO " + x.ToString().Replace("\r", "").Replace('\n', ' '); }
                o.WriteLine(r + "\t" + saida); o.Flush();
            }
            return 0;
        }
#endif
    }

    /// <summary>A flat button in the colours of the site.</summary>
    class Botao : Button
    {
        public bool Principal; bool dentro;
        public Botao() { SetStyle(ControlStyles.UserPaint | ControlStyles.AllPaintingInWmPaint | ControlStyles.OptimizedDoubleBuffer, true); Cursor = Cursors.Hand; }
        protected override void OnMouseEnter(EventArgs e) { dentro = true; Invalidate(); base.OnMouseEnter(e); }
        protected override void OnMouseLeave(EventArgs e) { dentro = false; Invalidate(); base.OnMouseLeave(e); }
        protected override void OnPaint(PaintEventArgs e)
        {
            var g = e.Graphics; g.Clear(Janela.Fundo); g.SmoothingMode = SmoothingMode.AntiAlias;
            var r = new Rectangle(0, 0, Width - 1, Height - 1); int d = Height / 4;
            Color fundo = Principal ? (dentro ? Janela.OuroClaro : Janela.Ouro) : (dentro ? Janela.Roxo : Janela.Painel), letra = Principal ? Janela.Tinta : Janela.Marfim;
            if (!Enabled) { fundo = Janela.Painel; letra = Janela.Apagado; }
            using (var c = new GraphicsPath())
            {
                c.AddArc(r.X, r.Y, d, d, 180, 90); c.AddArc(r.Right - d, r.Y, d, d, 270, 90); c.AddArc(r.Right - d, r.Bottom - d, d, d, 0, 90); c.AddArc(r.X, r.Bottom - d, d, d, 90, 90); c.CloseFigure();
                using (var b = new SolidBrush(fundo)) g.FillPath(b, c);
                using (var l = new Pen(Focused && Enabled ? Janela.Marfim : Janela.Linha, Focused && Enabled ? 2 : 1)) g.DrawPath(l, c);
            }
            TextRenderer.DrawText(g, Text, Font, r, letra, TextFormatFlags.HorizontalCenter | TextFormatFlags.VerticalCenter);
        }
    }

    class Janela : Form
    {
        public static readonly Color Fundo = Color.FromArgb(0x17, 0x13, 0x1d), Painel = Color.FromArgb(0x2a, 0x23, 0x36), Linha = Color.FromArgb(0x4a, 0x40, 0x5a), Marfim = Color.FromArgb(0xf4, 0xee, 0xe3),
            Suave = Color.FromArgb(0xc3, 0xba, 0xc9), Apagado = Color.FromArgb(0x7d, 0x74, 0x88), Ouro = Color.FromArgb(0xe7, 0xbd, 0x6a), OuroClaro = Color.FromArgb(0xf4, 0xd3, 0x92), Tinta = Color.FromArgb(0x2b, 0x1d, 0x05), Roxo = Color.FromArgb(0x3a, 0x31, 0x49);

        readonly float escala; readonly string continua; string pasta; Pacote online; bool consultou, ocupado, inteira; Version tem;
        readonly Label titulo, detalhe, onde; readonly Botao instalar, remover, jogar; readonly LinkLabel site, trocar; readonly ProgressBar barra;

        int S(double x) { return (int)Math.Round(x * escala); }

        /// <summary>"depois": what the app that was replaced by this one was doing, "instalar" or "jogar".</summary>
        public Janela(string pedida, string depois)
        {
            continua = depois;
            using (var g = CreateGraphics()) escala = g.DpiX / 96f;
            Text = "Refuge PT-BR"; Icon = Icon.ExtractAssociatedIcon(Application.ExecutablePath); BackColor = Fundo; ForeColor = Marfim;
            FormBorderStyle = FormBorderStyle.FixedSingle; MaximizeBox = false; StartPosition = FormStartPosition.CenterScreen; ClientSize = new Size(S(560), S(424));

            var capa = new PictureBox { Bounds = new Rectangle(0, 0, S(560), S(150)), SizeMode = PictureBoxSizeMode.Zoom };
            try { capa.Image = Image.FromStream(new MemoryStream(File.ReadAllBytes(Path.Combine(Aqui, "PTBR", "capa.png")))); /* FromFile would hold the file, and an update writes over it */ } catch (Exception) { }
            titulo = Texto("", 32, 170, 496, 34, 15f, Marfim, true);
            detalhe = Texto("", 32, 206, 496, 62, 10f, Suave, false);
            barra = new ProgressBar { Bounds = new Rectangle(S(32), S(268), S(496), S(4)), Style = ProgressBarStyle.Marquee, MarqueeAnimationSpeed = 25, Visible = false };
            instalar = Cria("Instalar", 32, 284, 240, true); remover = Cria("Remover", 288, 284, 110, false); jogar = Cria("Jogar", 414, 284, 114, false);
            onde = Texto("", 32, 342, 380, 20, 8.5f, Apagado, false); onde.AutoEllipsis = true;
            trocar = Elo("Trocar a pasta", 418, 342, 110, ContentAlignment.TopRight); trocar.LinkClicked += delegate { Escolher(); };
            Texto("Projeto de fã, gratuito e sem ligação oficial com o jogo.", 32, 386, 380, 20, 8.5f, Apagado, false);
            site = Elo("Ajuda e novidades", 398, 386, 130, ContentAlignment.TopRight); site.LinkClicked += delegate { Abrir(Nucleo.Site); };
            Controls.Add(capa); Controls.Add(barra);

            instalar.Click += delegate { if (pasta == null) Escolher(); else if (PedeZip()) Abrir(Nucleo.Site + "/releases/latest"); else if (!Nucleo.Traz(Aqui, pasta) && Nucleo.NaPasta(pasta) == null) Mostrar(); else Instalar(false); };
            remover.Click += delegate { Tirar(); };
            jogar.Click += delegate { if (Atrasada() && !PedeZip()) Instalar(true); else Jogar(); };

            pasta = Nucleo.EhPastaDoJogo(pedida) ? pedida : Nucleo.EhPastaDoJogo(Aqui) ? Aqui : Nucleo.Lembrada(Aqui); if (!Nucleo.EhPastaDoJogo(pasta)) pasta = null;
        }

        Label Texto(string t, int x, int y, int w, int h, float corpo, Color cor, bool forte)
        {
            var l = new Label { Text = t, Bounds = new Rectangle(S(x), S(y), S(w), S(h)), Font = new Font(forte ? "Segoe UI Semibold" : "Segoe UI", corpo), ForeColor = cor, BackColor = Fundo };
            Controls.Add(l); return l;
        }
        Botao Cria(string t, int x, int y, int w, bool principal)
        {
            var b = new Botao { Text = t, Bounds = new Rectangle(S(x), S(y), S(w), S(42)), Font = new Font("Segoe UI Semibold", 10.5f), Principal = principal };
            Controls.Add(b); return b;
        }
        LinkLabel Elo(string t, int x, int y, int w, ContentAlignment lado)
        {
            var l = new LinkLabel { Text = t, Bounds = new Rectangle(S(x), S(y), S(w), S(20)), TextAlign = lado, Font = new Font("Segoe UI", 8.5f), LinkColor = Color.FromArgb(0xb6, 0x91, 0xf5), ActiveLinkColor = Marfim, BackColor = Fundo, LinkBehavior = LinkBehavior.HoverUnderline };
            Controls.Add(l); return l;
        }

        protected override void OnShown(EventArgs e)
        {
            base.OnShown(e); Mostrar(); var limpa = new Thread((ThreadStart)delegate { Nucleo.Limpar(Application.ExecutablePath); }); limpa.IsBackground = true; limpa.Start();
            if (pasta != null && (continua == "instalar" || continua == "jogar")) { Instalar(continua == "jogar"); return; }
#if TESTE
            if (Environment.GetEnvironmentVariable("REFUGE_PTBR_CLIQUE") != null) { Instalar(false); return; }
#endif
            Fundo_(delegate { online = Nucleo.Publicado(); }, delegate { consultou = true; if (!ocupado) Mostrar(); });
        }

        /// <summary>The newest package at hand: the one in the game folder, the one that came in the zip beside this app, or the published one.</summary>
        Pacote Nova() { var n = Nucleo.NaPasta(Nucleo.Traz(Aqui, pasta) ? Aqui : pasta); return n == null || (online != null && online.Versao > n.Versao) ? online : n; }
        /// <summary>This app changes itself for the new one, once: the one that came from a change only installs.</summary>
        bool Troca() { return continua == null && Nucleo.Troca(Nucleo.Traz(Aqui, pasta) ? Aqui : pasta, online); }
        bool PedeZip() { return !Troca() && Nucleo.PedeZip(Nucleo.Traz(Aqui, pasta) ? Aqui : pasta, online); }
        bool Atrasada() { var n = Nova(); return tem != null && (!inteira || (n != null && n.Versao > tem) || Troca()); }

        /// <summary>Reads the folder again and says how things are.</summary>
        void Mostrar()
        {
            barra.Visible = false; trocar.Visible = pasta != null; onde.Text = pasta == null ? "" : "Pasta do jogo: " + pasta.TrimEnd('\\');
            if (pasta == null)
            {
                tem = null; titulo.Text = "Não achei o jogo nesta pasta";
                detalhe.Text = "A tradução precisa ficar na pasta do Refuge, onde está o PRM.exe. Clique no botão e mostre onde ela fica.";
                instalar.Text = "Escolher a pasta do jogo"; instalar.Enabled = true; remover.Enabled = jogar.Enabled = false; return;
            }
            tem = Nucleo.Instalada(pasta, out inteira); bool traz = Nucleo.Traz(Aqui, pasta); var nova = Nova(); instalar.Enabled = true; remover.Enabled = tem != null; jogar.Enabled = tem != null;
            jogar.Text = "Jogar";
            if (tem == null && !traz && Nucleo.NaPasta(pasta) == null)
            {
                titulo.Text = "Falta a pasta PTBR"; instalar.Text = "Procurar de novo";
                detalhe.Text = "Extraia o zip inteiro. O aplicativo e a pasta PTBR precisam ficar juntos.";
            }
            else if (PedeZip())
            {
                titulo.Text = "Saiu um pacote novo"; instalar.Text = "Baixar o pacote novo"; jogar.Enabled = tem != null;
                detalhe.Text = "A versão " + online.Versao + " precisa do zip novo. Baixe, extraia e abra o aplicativo que vem nele." + (online.Notas != "" ? " " + online.Notas : "");
            }
            else if (tem == null)
            {
                titulo.Text = "Pronto para instalar"; instalar.Text = "Instalar em português";
                detalhe.Text = "Versão " + nova.Versao + ". Descrições de skills e itens, buffs, NPCs, conquistas e menus em português. Nomes de skills, itens, monstros e mapas ficam em inglês.";
            }
            else if (Atrasada())
            {
                titulo.Text = inteira ? "Tem atualização da tradução" : "A tradução precisa ser reinstalada"; instalar.Text = inteira ? "Atualizar" : "Reinstalar"; jogar.Text = "Atualizar e jogar";
                detalhe.Text = inteira ? "Você tem a " + tem + " e já saiu a " + nova.Versao + "." + (nova.Notas != "" ? " " + nova.Notas : "") : "Falta um arquivo ou ele mudou desde a instalação. Se não der certo, baixe o zip de novo e extraia por cima.";
            }
            else
            {
                titulo.Text = "Tradução instalada"; instalar.Text = "Procurar atualização";
                detalhe.Text = "Versão " + tem + (!consultou ? ". Procurando atualização..." : online == null ? ". Sem internet para procurar atualização." : ", a mais nova.");
                try { if (!Nucleo.Compativel(pasta)) { titulo.Text = "O jogo mudou"; detalhe.Text = "O último patch mudou o jogo, e esta versão da tradução ainda não serve nele. O jogo abre normal, em inglês, até sair a próxima atualização da tradução."; } } catch (IOException) { }
            }
            jogar.Font = new Font("Segoe UI Semibold", jogar.Text.Length > 8 ? 8.5f : 10.5f);
        }

        static readonly string Aqui = AppDomain.CurrentDomain.BaseDirectory;
        /// <summary>This app is away from the game, such as in Downloads.</summary>
        bool Longe() { return !string.Equals(Path.GetFullPath(pasta).TrimEnd('\\'), Aqui.TrimEnd('\\'), StringComparison.OrdinalIgnoreCase); }

        /// <summary>Back from Explorer: the folder may have arrived.</summary>
        protected override void OnActivated(EventArgs e) { base.OnActivated(e); if (!ocupado && pasta != null && tem == null && instalar.Text != "Instalar em português" && Nucleo.NaPasta(pasta) != null) Mostrar(); }

        void Escolher()
        {
            using (var d = new FolderBrowserDialog { Description = "Escolha a pasta do Refuge, onde fica o PRM.exe", ShowNewFolderButton = false, SelectedPath = pasta ?? "" })
            {
                if (d.ShowDialog(this) != DialogResult.OK) return;
                if (Nucleo.EhPastaDoJogo(d.SelectedPath)) { pasta = d.SelectedPath; Mostrar(); }
                else MessageBox.Show(this, "Não achei o PRM.exe nessa pasta.", Text, MessageBoxButtons.OK, MessageBoxIcon.Warning);
            }
        }

        void Instalar(bool depoisJoga)
        {
            bool ja = tem != null, trocou = false; Version antes = tem;
            Trabalhar(delegate
            {
                online = Nucleo.Publicado() ?? online; consultou = true; bool boa; var v = Nucleo.Instalada(pasta, out boa);
                if (Troca()) { Nucleo.Trocar(Aqui, Application.ExecutablePath, pasta, online, Dizer); if (Longe()) Nucleo.Lembrar(Aqui, pasta); trocou = true; return; }
                if (v == null || !boa || Nucleo.Traz(Aqui, pasta) || (online != null && online.Versao > v)) Nucleo.Instalar(pasta, Aqui, online, Dizer);
                if (Longe()) Nucleo.Lembrar(Aqui, pasta);
            }, delegate
            {
                if (trocou) { System.Diagnostics.Process.Start(Application.ExecutablePath, "\"" + pasta.TrimEnd('\\') + "\" " + (depoisJoga ? "jogar" : "instalar")); Close(); return; }
                Mostrar();
                if (depoisJoga) { Jogar(); return; }
                if (!ja && tem != null && inteira) { titulo.Text = "Instalado. Bom jogo!"; detalhe.Text = "Abra o jogo pelo patcher, como sempre, ou pelo botão Jogar. " + (Longe() ? "Guarde este aplicativo com a pasta PTBR dele: é por aqui que você atualiza e remove." : "Se algum texto aparecer em inglês, me avisa."); }
                else if (tem != antes && inteira) titulo.Text = "Atualizado para a " + tem;
            });
        }

        void Tirar()
        {
            if (MessageBox.Show(this, "Remover a tradução? O jogo volta para o inglês.", Text, MessageBoxButtons.YesNo, MessageBoxIcon.Question) != DialogResult.Yes) return;
            Trabalhar(delegate { Nucleo.Remover(pasta, Dizer); }, delegate { Mostrar(); titulo.Text = "Tradução removida"; detalhe.Text = "O jogo voltou para o inglês. Para usar de novo, é só instalar. Para apagar de vez, apague a pasta PTBR do jogo e este aplicativo."; });
        }

        void Jogar() { try { Nucleo.Jogar(pasta); Close(); } catch (Aviso a) { Falha(a); } catch (Win32Exception) { } }      // the player said no to Windows
        void Abrir(string url) { try { System.Diagnostics.Process.Start(url); } catch (Exception) { } }
        void Dizer(string t) { BeginInvoke((Action)delegate { detalhe.Text = t; }); }

        void Trabalhar(Action faz, Action fim)
        {
            ocupado = true; instalar.Enabled = remover.Enabled = jogar.Enabled = trocar.Enabled = false; barra.Visible = true; titulo.Text = "Só um instante";
            Exception erro = null;
            Fundo_(delegate { try { faz(); } catch (Exception e) { erro = e; } }, delegate
            {
                ocupado = false; trocar.Enabled = true; if (erro == null) { fim(); return; }
                Mostrar(); Falha(erro);
            });
        }

        void Falha(Exception e)
        {
            if (e is UnauthorizedAccessException && !Administrador())
            {
                if (MessageBox.Show(this, "O Windows não deixou mudar os arquivos desta pasta. Quer abrir de novo como administrador?", Text, MessageBoxButtons.YesNo, MessageBoxIcon.Question) != DialogResult.Yes) return;
                try { System.Diagnostics.Process.Start(new System.Diagnostics.ProcessStartInfo(Application.ExecutablePath, "\"" + pasta.TrimEnd('\\') + "\"") { Verb = "runas", UseShellExecute = true }); Close(); } catch (Win32Exception) { }
                return;
            }
            MessageBox.Show(this, e is Aviso ? e.Message : "Não deu certo: " + e.Message, Text, MessageBoxButtons.OK, MessageBoxIcon.Warning);
        }

        static bool Administrador() { return new System.Security.Principal.WindowsPrincipal(System.Security.Principal.WindowsIdentity.GetCurrent()).IsInRole(System.Security.Principal.WindowsBuiltInRole.Administrator); }

        void Fundo_(Action faz, Action fim)
        {
            var t = new Thread((ThreadStart)delegate { faz(); try { BeginInvoke(fim); } catch (InvalidOperationException) { } }); t.IsBackground = true; t.Start();
        }
    }
}
