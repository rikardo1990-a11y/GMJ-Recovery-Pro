using System;
using System.Drawing;
using System.Windows.Forms;
using System.IO;
using System.Threading;
using System.ComponentModel;
using System.Collections.Generic;
using System.Diagnostics;
using System.Linq;

namespace GMJ.Performance
{
    public sealed partial class Window : Form
    {
        static readonly Color Ink=Color.FromArgb(22,43,67), Blue=Color.FromArgb(18,87,174),
            Pale=Color.FromArgb(237,244,253), Amber=Color.FromArgb(147,75,4), Red=Color.FromArgb(166,36,54);
        readonly TabControl tabs=new TabControl { Dock=DockStyle.Fill };
        readonly Label title=Caption(16,true), reason=Caption(10,false), status=Caption(9,false);
        readonly Label[] meters=new Label[4];
        readonly ProgressBar progress=new ProgressBar { Dock=DockStyle.Fill };
        readonly DataGridView overview=Grid(), apps=Grid();
        readonly TextBox report=new TextBox { Multiline=true,ScrollBars=ScrollBars.Vertical,Dock=DockStyle.Fill,
            ReadOnly=true,BackColor=Color.White,ForeColor=Ink,BorderStyle=BorderStyle.None };
        readonly Button fix=Btn("Corrigir automaticamente",true), quick=Btn("Nova análise",false), longer=Btn("Análise longa",false),
            undo=Btn("Desfazer ajustes",false), pdf=Btn("Salvar PDF",false), stop=Btn("Cancelar",false);
        readonly System.Windows.Forms.Timer timer=new System.Windows.Forms.Timer { Interval=1000 };
        readonly Adjustments tuning=new Adjustments();
        readonly List<string> actions=new List<string>();
        readonly BackgroundWorker work=new BackgroundWorker { WorkerReportsProgress=true };
        readonly Stopwatch clock=new Stopwatch();
        Study latest,original;
        CancellationTokenSource cancel;
        bool closePending,correcting,consumed;
        readonly int samples;
        int seconds;
        public string Route { get; private set; }
        public event EventHandler ExportRequested;
        public bool HasResult { get { return latest!=null && !work.IsBusy && overview.Rows.Count>0 && pdf.Enabled; } }
        public string StatusText { get { return status.Text; } }
        public string Summary { get { return latest==null?"Sem medição concluída":latest.Title+" | "+actions.Count+" registros"; } }
        static Label Caption(float size,bool bold)
        {
            return new Label { Dock=DockStyle.Fill, Font=new Font("Segoe UI",size,bold?FontStyle.Bold:FontStyle.Regular),
                ForeColor=Ink,TextAlign=ContentAlignment.MiddleLeft,AutoEllipsis=true,UseMnemonic=false };
        }
        static Button Btn(string text,bool primary)
        {
            var b=new Button { Text=text,FlatStyle=FlatStyle.Flat,AutoSize=true,AutoSizeMode=AutoSizeMode.GrowAndShrink,
                Padding=new Padding(8,4,8,4),Margin=new Padding(3),Cursor=Cursors.Hand,BackColor=primary?Blue:Pale,
                ForeColor=primary?Color.White:Blue,UseVisualStyleBackColor=false,Font=new Font("Segoe UI",9.5f,FontStyle.Bold) };
            b.FlatAppearance.BorderSize=0;
            return b;
        }
        static DataGridView Grid()
        {
            var g=new DataGridView { ReadOnly=true,AllowUserToAddRows=false,AllowUserToDeleteRows=false,AllowUserToResizeRows=false,
                MultiSelect=false,RowHeadersVisible=false,BackgroundColor=Color.White,Dock=DockStyle.Fill,
                BorderStyle=BorderStyle.None,CellBorderStyle=DataGridViewCellBorderStyle.SingleHorizontal,
                GridColor=Color.FromArgb(222,231,242),SelectionMode=DataGridViewSelectionMode.FullRowSelect,
                AutoSizeColumnsMode=DataGridViewAutoSizeColumnsMode.Fill,AutoSizeRowsMode=DataGridViewAutoSizeRowsMode.AllCells,
                EnableHeadersVisualStyles=false,ColumnHeadersHeightSizeMode=DataGridViewColumnHeadersHeightSizeMode.AutoSize };
            g.ColumnHeadersDefaultCellStyle.BackColor=Ink;g.ColumnHeadersDefaultCellStyle.ForeColor=Color.White;
            g.ColumnHeadersDefaultCellStyle.Padding=new Padding(7,6,7,6);
            g.DefaultCellStyle.ForeColor=Ink;g.DefaultCellStyle.WrapMode=DataGridViewTriState.True;
            g.DefaultCellStyle.SelectionBackColor=Color.FromArgb(210,231,253);g.DefaultCellStyle.SelectionForeColor=Ink;
            g.DefaultCellStyle.Padding=new Padding(7,7,7,7);
            g.AlternatingRowsDefaultCellStyle.BackColor=Color.FromArgb(247,250,254);
            return g;
        }
        static void Col(DataGridView g,string text,int weight,bool number)
        {
            var c=new DataGridViewTextBoxColumn { HeaderText=text, FillWeight=weight, MinimumWidth=68,
                SortMode=number?DataGridViewColumnSortMode.Automatic:DataGridViewColumnSortMode.NotSortable };
            if(number) { c.ValueType=typeof(double); c.DefaultCellStyle.Format="N1";c.DefaultCellStyle.NullValue="n/d"; }
            g.Columns.Add(c);
        }
        static FlowLayoutPanel Bar()
        {
            return new FlowLayoutPanel { Dock=DockStyle.Fill,AutoSize=true,WrapContents=true,Margin=new Padding(0) };
        }
        static void Row(TableLayoutPanel table,Control c,SizeType type,float size)
        {
            int n=table.RowStyles.Count;table.RowStyles.Add(new RowStyle(type,size));table.Controls.Add(c,0,n);
        }
        TabPage Page(string name)
        {
            var p=new TabPage(name) { BackColor=Color.White,Padding=new Padding(6) };tabs.TabPages.Add(p);return p;
        }
        void OpenSystem(string item)
        {
            try
            {
                if(item=="taskmgr")
                    Process.Start(new ProcessStartInfo(Path.Combine(Environment.SystemDirectory,"Taskmgr.exe")) { UseShellExecute=false });
                else Process.Start(new ProcessStartInfo(item){UseShellExecute=true});
            }
            catch { MessageBox.Show(this,"Esta ferramenta não está disponível neste Windows.","PC lento"); }
        }
        public Window() : this(12) {}
        public Window(int initialSamples)
        {
            samples=initialSamples==6?6:12;
            Text="PC lento   |   GMJ Recovery Pro";StartPosition=FormStartPosition.CenterParent;
            Font=new Font("Segoe UI",10f); BackColor=Color.White;ForeColor=Ink;
            AutoScaleMode=AutoScaleMode.Dpi;
            var area=Screen.PrimaryScreen.WorkingArea;
            Size=new Size(Math.Min(1050,area.Width),Math.Min(740,area.Height));
            MinimumSize=new Size(Math.Min(680,area.Width),Math.Min(500,area.Height));
            var layout=new TableLayoutPanel { Dock=DockStyle.Fill,ColumnCount=1,RowCount=8,Padding=new Padding(15,10,15,10) };
            layout.ColumnStyles.Add(new ColumnStyle(SizeType.Percent,100));
            Controls.Add(layout);
            Row(layout,title,SizeType.Absolute,40);Row(layout,reason,SizeType.Absolute,32);
            var strip=new TableLayoutPanel { Dock=DockStyle.Fill,ColumnCount=4,RowCount=1,Margin=new Padding(0,4,0,8) };
            for(int i=0;i<4;i++)
            {
                strip.ColumnStyles.Add(new ColumnStyle(SizeType.Percent,25));
                var l=Caption(10,true);l.Padding=new Padding(10,2,3,2);l.BackColor=Pale;
                meters[i]=l;strip.Controls.Add(l,i,0);
            }
            Row(layout,strip,SizeType.Absolute,76);
            Row(layout,progress,SizeType.Absolute,13);
            Row(layout,status,SizeType.Absolute,32);
            Row(layout,tabs,SizeType.Percent,100);
            Col(overview,"Verificação",22,false);Col(overview,"O que foi medido",32,false);Col(overview,"O que fazer",46,false);
            Page("  Diagnóstico  ").Controls.Add(overview);
            Col(apps,"Programa  ·  PID",36,false);Col(apps,"CPU média (%)",18,true);Col(apps,"RAM (MiB)",16,true);
            Col(apps,"E/S (MiB/s)",16,true);Col(apps,"Amostras",14,true);
            apps.Columns[4].DefaultCellStyle.Format="N0";
            var appPage=Page("  Programas  ");
            var note=Caption(9,false);note.Dock=DockStyle.Bottom;note.Height=48;
            note.Text="Maiores consumos por processo. Ordene clicando nos números do cabeçalho. E/S inclui arquivos, dispositivos e rede. A RAM residente pode ser compartilhada.";
            appPage.Controls.Add(apps);appPage.Controls.Add(note);
            report.Font=new Font("Segoe UI",10);Page("  Antes e depois  ").Controls.Add(report);
            var links=Bar();var commands=Bar();
            var mgr=Btn("Gerenciador de Tarefas",false);mgr.Click+=delegate{OpenSystem("taskmgr");};
            var start=Btn("Inicialização",false);start.Click+=delegate{OpenSystem("ms-settings:startupapps");};
            var storage=Btn("Armazenamento",false);storage.Click+=delegate{OpenSystem("ms-settings:storagesense");};
            var disk=Btn("Saúde do disco",false);disk.Click+=delegate{Route="disk";Close();};
            var backup=Btn("Salvar arquivos",false);backup.Click+=delegate{Route="backup";Close();};
            links.Controls.AddRange(new Control[]{mgr,start,storage,disk,backup});
            Row(layout,links,SizeType.AutoSize,0);
            commands.Controls.AddRange(new Control[]{fix,quick,longer,undo,pdf,stop});
            Row(layout,commands,SizeType.AutoSize,0);
            quick.Click+=delegate{Begin(12,null);};
            longer.Click+=delegate{Begin(45,null);};
            fix.Click+=delegate{Review();};
            stop.Click+=delegate{if(work.IsBusy) CancelWork();else Close();};
            undo.Click+=delegate{Restore(true);};
            pdf.Click+=delegate{if(HasResult && ExportRequested!=null)ExportRequested(this,EventArgs.Empty);};
            work.DoWork+=Collect;work.ProgressChanged+=Progress;work.RunWorkerCompleted+=Complete;
            Shown+=delegate{timer.Start();Begin(samples,null);};
            timer.Tick+=delegate{
                if(tuning.Active)Restore(false);
                if(work.IsBusy && clock.Elapsed.TotalSeconds>(correcting?140:seconds+55) && !cancel.IsCancellationRequested) CancelWork();
                if(!work.IsBusy && latest!=null && Adjustments.Stale(latest,DateTime.Now) && fix.Enabled)
                { fix.Enabled=false;status.Text="Faça uma nova análise para atualizar as opções de correção."; }
            };
            FormClosing+=delegate(object sender,FormClosingEventArgs e) {
                if(work.IsBusy) { closePending=true;e.Cancel=true;CancelWork();return; }
                timer.Stop(); tuning.Restore(true,AddLog);
                if(tuning.Active)MessageBox.Show(this,"Algum ajuste não pôde ser restaurado. Confira o plano de energia e as prioridades no Windows.","PC lento");
            };
            FormClosed+=delegate{timer.Dispose();work.Dispose();if(cancel!=null)cancel.Dispose();};
            Buttons();
        }
        sealed class Choice { public bool Priority,Plan,Files,Startup,Services,Restart; }
        void AddLog(string line)
        { lock(actions) actions.Add(DateTime.Now.ToString("HH:mm:ss")+"   "+line); }
        void Buttons()
        {
            bool idle=!work.IsBusy;
            stop.Text=idle?"Fechar":"Cancelar"; stop.Enabled=true;
            quick.Enabled=longer.Enabled=idle;
            pdf.Enabled=idle && latest!=null;
            undo.Enabled=idle && (tuning.Active || tuning.HasPermanent || tuning.RestartScheduled);
            fix.Enabled=idle && !consumed && !tuning.Active && latest!=null && latest.CanAct && !Adjustments.Stale(latest,DateTime.Now);
        }
        void Begin(int count,Choice change)
        {
            if(work.IsBusy)return;
            if(cancel!=null)cancel.Dispose();
            cancel=new CancellationTokenSource();correcting=change!=null;seconds=count;
            if(correcting) { original=latest;consumed=true;AddLog("Correção autorizada. Conferindo as condições atuais."); }
            progress.Value=0;clock.Restart();
            title.Text=correcting?"Conferindo e aplicando os ajustes":"Analisando a lentidão"; title.ForeColor=Ink;
            reason.Text="Continue usando o PC como de costume para medir a carga real.";
            if(latest==null)
            {
                string[] names={"Processador","Memória","Disco ativo","Espaço livre"};
                for(int i=0;i<4;i++)meters[i].Text=names[i]+"\nA medir";
            }
            status.Text=correcting?"As alterações confirmadas aparecerão em Antes e depois.":"Iniciando medição local. Nenhuma alteração.";
            work.RunWorkerAsync(change);Buttons();
        }
        void Collect(object o,DoWorkEventArgs e)
        {
            var c=e.Argument as Choice;var token=cancel.Token;
            try
            {
                if(c!=null)
                {
                    tuning.Apply(original,c.Priority,c.Plan,c.Files,c.Startup,c.Services,c.Restart,token,AddLog);
                    token.ThrowIfCancellationRequested();
                    work.ReportProgress(0,"Repetindo a análise para comparar os resultados...");
                }
                e.Result=WindowsProbe.Run(seconds,token,delegate(int n,string text){work.ReportProgress(n,text);});
            }
            catch(OperationCanceledException) { e.Cancel=true; }
        }
        void CancelWork()
        {
            cancel.Cancel();stop.Enabled=false;
            status.Text="Interrompendo. Itens já excluídos não poderão ser restaurados.";
        }
        void Progress(object o,ProgressChangedEventArgs e)
        {
            if(!work.IsBusy || cancel.IsCancellationRequested)return;
            progress.Value=e.ProgressPercentage;
            status.Text=(correcting?"Conferência   •   ":"")+e.UserState;
            if(correcting && e.ProgressPercentage>0)title.Text="Medindo novamente após os ajustes";
        }
        void Complete(object o,RunWorkerCompletedEventArgs e)
        {
            clock.Stop();
            if(e.Cancelled || e.Error!=null || cancel.IsCancellationRequested)
            {
                progress.Value=0;
                title.Text=e.Error==null?"Análise interrompida":"Medição incompleta";
                status.Text=e.Error==null?"Operação interrompida.":"Falha na medição: "+e.Error.GetBaseException().Message;
                reason.Text=latest==null?"Tente medir novamente.":"Os números exibidos são da última leitura concluída.";
                if(correcting)
                {
                    AddLog("Conferência interrompida. Não foi possível confirmar o resultado.");Restore(true); RefreshReport();
                    tabs.SelectedIndex=2;
                }
            }
            else
            {
                if(!correcting && !tuning.Active) original=latest;
                latest=(Study)e.Result;consumed=false;
                progress.Value=100;
                Render();
                status.Text=latest.Danger?"Correções bloqueadas. Confira o aviso de armazenamento.":
                    tuning.Active?"Ajustes temporários ativos. Use Desfazer ajustes para restaurá-los.":
                    latest.CanAct?"Há correções disponíveis. Revise o que será feito antes de aplicar.":
                    "Nenhuma correção automática indicada. Confira as orientações abaixo.";
                if(correcting) { tabs.SelectedIndex=latest.Danger?0:2; if(latest.Danger) Restore(true); }
                else tabs.SelectedIndex=0;
            }
            correcting=false;Buttons();if(closePending) Close();
        }
        void Meter(int i,string name,string value,bool alert)
        {
            meters[i].Text=name+"\n"+value;
            meters[i].BackColor=alert?Color.FromArgb(255,241,214):Pale;
            meters[i].ForeColor=alert?Amber:Ink;
        }
        void Render()
        {
            var s=latest;
            title.Text=s.Title; title.ForeColor=s.Danger?Red:Ink;reason.Text=s.MainReason;
            Meter(0,"CPU média",Study.Num(s.Cpu,"%"),s.CpuHigh);
            Meter(1,"RAM em uso",Study.Num(s.Ram,"%"),s.MemoryHigh);
            Meter(2,"Disco ativo",Study.Num(s.Active,"%"),s.DiskSlow);
            Meter(3,"Espaço livre",Study.Num(s.Free," GiB"),s.LowSpace);
            overview.Rows.Clear();
            foreach(var r in s.Findings)
            {
                string prefix=r.Level==3?"ALERTA\n":r.Level==2?"ATENÇÃO\n":r.Level==1?"REVISAR\n":"";
                int row=overview.Rows.Add(prefix+r.Title,r.Evidence,r.Advice);
                var c=overview.Rows[row].Cells[0];
                if(r.Level>0) { c.Style.ForeColor=r.Level==3?Red:Amber;c.Style.SelectionForeColor=c.Style.ForeColor; }
            }
            overview.ClearSelection();
            apps.Rows.Clear();
            foreach(var a in s.Top()) apps.Rows.Add(a.Display,a.Cpu,a.MiB,a.Io,(double)a.Seen);
            apps.ClearSelection();
            RefreshReport();
        }
        internal static string Difference(string label,double? a,double? b,string unit)
        {
            return label+"     "+Study.Num(a,unit)+"   ->   "+Study.Num(b,unit);
        }
        IEnumerable<string> Compare()
        {
            if(original==null || Object.ReferenceEquals(original,latest))
            { yield return "Faça outra medição ou aplique uma correção para comparar os resultados.";yield break; }
            yield return "ANTES   "+original.Finished.ToString("HH:mm:ss")+"     /     DEPOIS   "+latest.Finished.ToString("HH:mm:ss");
            yield return Difference("Processador",original.Cpu,latest.Cpu,"%");
            yield return Difference("Memória em uso",original.Ram,latest.Ram,"%");
            yield return Difference("Memória disponível",original.Available,latest.Available," MiB");
            yield return Difference("Disco ativo",original.Active,latest.Active,"%");
            yield return Difference("Espera do disco",original.Latency,latest.Latency," ms");
            yield return Difference("Espaço livre",original.Free,latest.Free," GiB");
            yield return "Compare sob a mesma carga. Uma leitura menor sozinha não comprova a solução.";
        }
        string[] History()
        {
            var lines=Compare().ToList();
            lines.Add("");lines.Add("AÇÕES NESTA JANELA");
            lock(actions)
            {
                if(actions.Count==0) lines.Add("Nenhuma correção executada.");
                else lines.AddRange(actions);
            }
            if(tuning.Active) lines.Add("Ajustes temporários ativos. Desfazer ajustes não recupera temporários excluídos.");
            return lines.ToArray();
        }
        public string[] ReportLines()
        {
            if(latest==null)return new string[0];
            var list=new List<string>{"GMJ Recovery Pro 1.3.0  |  PC lento",""};
            list.AddRange(History());
            list.Add("");list.AddRange(latest.Lines("MEDIÇÃO MAIS RECENTE"));
            if(original!=null && !Object.ReferenceEquals(original,latest)) { list.Add("");list.AddRange(original.Lines("REFERÊNCIA")); }
            return list.ToArray();
        }
        void RefreshReport()
        {
            if(latest!=null) {report.Lines=History();report.SelectionStart=0;report.ScrollToCaret();}
        }
        void Restore(bool all)
        {
            if(!tuning.Active && !(all && (tuning.HasPermanent || tuning.RestartScheduled)))return;
            int before;
            lock(actions)before=actions.Count;
            tuning.Restore(all,AddLog);
            if(all) { tuning.UndoPermanent(AddLog); tuning.CancelRestart(AddLog); }
            int after;
            lock(actions)after=actions.Count;
            if(all || !tuning.Active || before!=after)
            {
                if(!work.IsBusy)
                    status.Text=tuning.Active?"Há ajustes temporários ativos. Confira Antes e depois.":"Ajustes temporários encerrados. Confira Antes e depois.";
                if(all || !tuning.Active) consumed=true;
                RefreshReport();Buttons();
            }
        }
        static CheckBox Option(string text,bool selected)
        {
            return new CheckBox { AutoSize=true,MaximumSize=new Size(555,0), Text=text,Checked=selected,UseMnemonic=false,Margin=new Padding(5,9,5,9) };
        }
        void Review()
        {
            if(latest==null || !fix.Enabled || tuning.Active)return;
            if(Adjustments.Stale(latest,DateTime.Now)) { Buttons();status.Text="Medição expirada. Analise novamente.";return; }
            using(var d=new Form { Text="Confirmar correções",Font=Font,BackColor=Color.White,ForeColor=Ink,
                    StartPosition=FormStartPosition.CenterParent,Size=new Size(625,455),MinimumSize=new Size(480,380),
                    MinimizeBox=false,MaximizeBox=false,ShowInTaskbar=false,Icon=Icon })
            {
                var panel=new FlowLayoutPanel { Dock=DockStyle.Fill,FlowDirection=FlowDirection.TopDown,WrapContents=false,
                    AutoScroll=true,Padding=new Padding(15) };
                var header=Caption(13,true);header.Text="O que será feito";header.Dock=DockStyle.None;header.Size=new Size(400,32);
                panel.Controls.Add(header);
                string who=String.Join(", ",latest.Candidates.Select(a=>a.Name+" (PID "+a.Id+")"));
                var priority=Option("Reduzir temporariamente a prioridade de "+who+". O ajuste termina ao voltar a esse programa.",true);
                var energy=Option("Trocar Economia por Equilibrado enquanto o PC estiver na tomada. O consumo pode aumentar.",true);
                var files=Option("Excluir permanentemente "+latest.Files.Count+" arquivo(s) .tmp de pelo menos 14 dias na pasta temporária do usuário ("+
                    Study.SizeText(latest.Bytes)+" estimados). A exclusão não pode ser desfeita.",false);
                var startFix=Option("Remover "+latest.StartupItems.Count(x=>x.Action)+" entrada(s) da inicialização: órfãs, duplicadas de versão antiga (mantém a mais nova) e atualizadores conhecidos. Reversível em Desfazer ajustes.",true);
                var svcFix=Option("Passar "+latest.Services.Count(x=>x.Candidate)+" serviço(s) de atualizador de Automático para Manual, sem parar o serviço agora. Reversível em Desfazer ajustes.",true);
                var reboot=Option("Agendar a reinicialização do Windows em 60 minutos (há uma pendente). Dá para cancelar depois com shutdown /a.",false);
                if(latest.Candidates.Count>0) panel.Controls.Add(priority);
                if(latest.ChangePlan)panel.Controls.Add(energy);
                if(latest.CanClean) panel.Controls.Add(files);
                if(latest.CanFixStartup) panel.Controls.Add(startFix);
                if(latest.CanFixServices) panel.Controls.Add(svcFix);
                if(latest.Pending) panel.Controls.Add(reboot);
                var notice=Caption(9,false);notice.Dock=DockStyle.None;notice.Size=new Size(550,77);
                notice.Text="Prioridades e energia voltam ao normal em até 10 minutos ou ao fechar esta tela normalmente. Inicialização e serviços ficam alterados até você usar Desfazer ajustes. Nenhum aplicativo será encerrado e nada será reiniciado sem a opção marcada. O GMJ vai medir o PC de novo.";
                panel.Controls.Add(notice);
                var bar=Bar();bar.Dock=DockStyle.Bottom;bar.Padding=new Padding(13,5,5,12);
                var ok=Btn("Aplicar e medir",true);ok.DialogResult=DialogResult.OK;
                var back=Btn("Cancelar",false);back.DialogResult=DialogResult.Cancel;d.CancelButton=back;
                bar.Controls.Add(ok);bar.Controls.Add(back);d.Controls.Add(panel);d.Controls.Add(bar);
                EventHandler update=delegate { ok.Enabled=(latest.Candidates.Count>0 && priority.Checked) ||
                    (latest.ChangePlan && energy.Checked) || (latest.CanClean && files.Checked) ||
                    (latest.CanFixStartup && startFix.Checked) || (latest.CanFixServices && svcFix.Checked) ||
                    (latest.Pending && reboot.Checked); };
                priority.CheckedChanged+=update;energy.CheckedChanged+=update;files.CheckedChanged+=update;startFix.CheckedChanged+=update;svcFix.CheckedChanged+=update;reboot.CheckedChanged+=update;update(null,EventArgs.Empty);
                if(d.ShowDialog(this)!=DialogResult.OK || !ok.Enabled)return;
                if(Adjustments.Stale(latest,DateTime.Now)) {status.Text="Medição expirada. Analise novamente.";return;}
                Begin(latest.Target,new Choice { Priority=latest.Candidates.Count>0 && priority.Checked,
                    Plan=latest.ChangePlan && energy.Checked,Files=latest.CanClean && files.Checked,
                    Startup=latest.CanFixStartup && startFix.Checked,Services=latest.CanFixServices && svcFix.Checked,
                    Restart=latest.Pending && reboot.Checked });
            }
        }
    }
}
