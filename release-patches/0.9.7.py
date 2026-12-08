from pathlib import Path
import sys,zipfile
base,output=map(Path,sys.argv[1:3])
card="using System;\nusing System.Drawing;\nusing System.Drawing.Drawing2D;\nusing System.Windows.Forms;\npublic sealed class GMJActionCard : Button {\n public bool Compact {get;set;}\n bool hover,pressed;\n public GMJActionCard() {\n  SetStyle(ControlStyles.UserPaint|ControlStyles.AllPaintingInWmPaint|ControlStyles.OptimizedDoubleBuffer|ControlStyles.ResizeRedraw,true);\n  FlatStyle=FlatStyle.Flat; FlatAppearance.BorderSize=0; Cursor=Cursors.Hand;\n }\n protected override void OnMouseEnter(EventArgs e){base.OnMouseEnter(e);hover=true;Invalidate();}\n protected override void OnMouseLeave(EventArgs e){base.OnMouseLeave(e);hover=false;pressed=false;Invalidate();}\n protected override void OnMouseDown(MouseEventArgs e){base.OnMouseDown(e);pressed=e.Button==MouseButtons.Left;Invalidate();}\n protected override void OnMouseUp(MouseEventArgs e){base.OnMouseUp(e);pressed=false;Invalidate();}\n protected override void OnGotFocus(EventArgs e){base.OnGotFocus(e);Invalidate();}\n protected override void OnLostFocus(EventArgs e){base.OnLostFocus(e);Invalidate();}\n protected override void OnEnabledChanged(EventArgs e){base.OnEnabledChanged(e);Invalidate();}\n static Color Blend(Color a,Color b,double t){return Color.FromArgb((int)(a.R*(1-t)+b.R*t),(int)(a.G*(1-t)+b.G*t),(int)(a.B*(1-t)+b.B*t));}\n static GraphicsPath Rounded(RectangleF r,float radius){\n  float d=radius*2;var p=new GraphicsPath();\n  p.AddArc(r.X,r.Y,d,d,180,90);p.AddArc(r.Right-d,r.Y,d,d,270,90);\n  p.AddArc(r.Right-d,r.Bottom-d,d,d,0,90);p.AddArc(r.X,r.Bottom-d,d,d,90,90);p.CloseFigure();return p;\n }\n static void Line(Graphics g,Pen p,params float[] xy){for(int i=0;i+3<xy.Length;i+=2)g.DrawLine(p,xy[i],xy[i+1],xy[i+2],xy[i+3]);}\n static void Icon(Graphics g,string title,Color color,float x,float y,float size){\n  var state=g.Save();g.TranslateTransform(x,y);g.ScaleTransform(size/24f,size/24f);\n  string s=title.ToLowerInvariant();\n  using(var p=new Pen(color,1.8f)){\n   p.StartCap=LineCap.Round;p.EndCap=LineCap.Round;p.LineJoin=LineJoin.Round;\n   if(s.Contains(\"repar\")||s.Contains(\"sos\")){\n    Line(g,p,12,2,21,6,20,13,17,18,12,22,7,18,4,13,3,6,12,2);Line(g,p,8,12,11,15,16,9);\n   }else if(s.Contains(\"pendrive\")||s.Contains(\"usb\")){\n    g.DrawRectangle(p,8,8,8,12);g.DrawRectangle(p,10,3,4,5);Line(g,p,10,5,10,6);Line(g,p,14,5,14,6);Line(g,p,10,20,14,20);\n   }else if(s.Contains(\"ssd\")||s.Contains(\"disco\")||s.Contains(\"clon\")){\n    g.DrawRectangle(p,3,5,18,14);Line(g,p,3,14,21,14);g.DrawEllipse(p,6,16,1.7f,1.7f);Line(g,p,12,17,18,17);\n   }else if(s.Contains(\"salvar\")||s.Contains(\"backup\")||s.Contains(\"arquivo\")){\n    Line(g,p,3,6,9,6,11,9,21,9,21,20,3,20,3,6);Line(g,p,12,11,12,17);Line(g,p,9,14,12,17,15,14);\n   }else if(s.Contains(\"baixar\")){\n    Line(g,p,12,3,12,15);Line(g,p,7,10,12,15,17,10);Line(g,p,4,16,4,21,20,21,20,16);\n   }else if(s.Contains(\"atualiz\")){\n    g.DrawArc(p,4,4,16,16,25,155);g.DrawArc(p,4,4,16,16,205,155);Line(g,p,4,3,4,9,10,9);Line(g,p,20,21,20,15,14,15);\n   }else if(s.Contains(\"windows\")||s.Contains(\"boot\")||s.Contains(\"sistemas\")){\n    g.DrawRectangle(p,3,4,18,13);Line(g,p,12,17,12,21);Line(g,p,7,21,17,21);Line(g,p,7,10,10,10,10,7);Line(g,p,14,7,14,10,17,10);\n   }else if(s.Contains(\"buscar\")||s.Contains(\"diagn\")){\n    g.DrawEllipse(p,3,3,13,13);Line(g,p,14,14,21,21);Line(g,p,6,10,8,10,10,7,12,12,14,10);\n   }else if(s.Contains(\"favorit\")){\n    Line(g,p,12,3,15,9,22,10,17,15,18,22,12,18,6,22,7,15,2,10,9,9,12,3);\n   }else if(s.Contains(\"tema\")){\n    g.DrawEllipse(p,3,3,18,18);g.DrawEllipse(p,7,7,2,2);g.DrawEllipse(p,14,7,2,2);g.DrawEllipse(p,7,14,2,2);Line(g,p,14,16,18,16);\n   }else if(s.Contains(\"limp\")){\n    Line(g,p,14,3,20,9,13,16,7,10,14,3);Line(g,p,7,10,3,15,9,21,13,16);Line(g,p,7,14,5,18);\n   }else if(s==\"início\"||s==\"inicio\"){\n    Line(g,p,3,11,12,3,21,11);Line(g,p,5,10,5,21,10,21,10,15,14,15,14,21,19,21,19,10);\n   }else{\n    g.DrawEllipse(p,6,6,12,12);g.DrawEllipse(p,10,10,4,4);Line(g,p,12,2,12,6);Line(g,p,12,18,12,22);Line(g,p,2,12,6,12);Line(g,p,18,12,22,12);\n   }\n  }g.Restore(state);\n }\n protected override void OnPaint(PaintEventArgs e){\n  Graphics g=e.Graphics;g.SmoothingMode=SmoothingMode.AntiAlias;\n  Color parent=Parent==null?BackColor:Parent.BackColor;\n  g.Clear(parent);\n  if(Width<20||Height<20)return;\n  Color accent=ForeColor.GetBrightness()>.6f?Color.FromArgb(104,192,255):Color.FromArgb(25,85,175);\n  Color fill=hover?Blend(BackColor,ForeColor,pressed ? 0.16 : 0.07):BackColor;\n  Color fg=Enabled?ForeColor:Blend(ForeColor,BackColor,.5);\n  string[] lines=Text.Replace(\"\\r\",\"\").Split(new[]{'\\n'},2);\n  string title=lines[0], detail=lines.Length>1?lines[1]:\"\";\n  float size=Compact?22:34, ix=Compact?10:12, iy=(Height-size)/2f;\n  RectangleF bounds=new RectangleF(1,1,Width-3,Height-3);\n  using(var path=Rounded(bounds,Compact?6:11))\n  using(var bg=new SolidBrush(fill))\n  using(var border=new Pen(Blend(fill,fg,Focused ? 0.48 : 0.13))) {\n   g.FillPath(bg,path);g.DrawPath(border,path);\n  }\n  if(!Compact){\n   using(var tile=Rounded(new RectangleF(ix-3,iy-3,size+6,size+6),8))\n   using(var b=new SolidBrush(Blend(fill,accent,.15)))g.FillPath(b,tile);\n  }\n  Icon(g,title,Compact?fg:accent,ix+(Compact?0:3),iy+(Compact?0:3),size-(Compact?0:6));\n  int left=(int)(ix+size+(Compact?9:16));\n  int right=Compact?8:19;\n  using(var main=new Font(\"Segoe UI\",Compact?9.5f:11f,Compact?FontStyle.Regular:FontStyle.Bold))\n  using(var sub=new Font(\"Segoe UI\",9f,FontStyle.Regular)){\n   var flags=TextFormatFlags.EndEllipsis|TextFormatFlags.SingleLine|TextFormatFlags.NoPrefix;\n   int ty=Compact?0:detail.Length>0?(Height-40)/2:(Height-23)/2;\n   int th=Compact?Height:23;\n   TextRenderer.DrawText(g,title,main,new Rectangle(left,ty,Math.Max(0,Width-left-right),th),fg,flags|TextFormatFlags.VerticalCenter);\n   if(!Compact&&detail.Length>0)TextRenderer.DrawText(g,detail,sub,new Rectangle(left,ty+24,Math.Max(0,Width-left-8),19),Blend(fg,fill,.28),flags);\n  }\n  if(!Compact&&Enabled){\n   using(var p=new Pen(Blend(fg,fill,.35),1.5f))Line(g,p,Width-13,Height/2-4,Width-9,Height/2,Width-13,Height/2+4);\n  }\n  if(Focused&&ShowFocusCues)ControlPaint.DrawFocusRectangle(g,new Rectangle(5,5,Width-10,Height-10),fg,fill);\n }\n}"
with zipfile.ZipFile(base) as z,zipfile.ZipFile(output,'w',zipfile.ZIP_DEFLATED) as out:
 for n in z.namelist():
  b=z.read(n)
  if n.endswith(('.ps1','.c','.cs','.txt','.yml','.py')) and '/GMJ-Fido' not in n:
   s=b.decode('utf-8').replace('0.9.6','0.9.7').replace('GMJ-096-','GMJ-097-')
   if n=='branding.py':
    s=s.replace('9,6<<16','9,7<<16')
   if n=='payload/GMJ-Recovery.ps1':
    anchor='[System.Windows.Forms.Application]::EnableVisualStyles()'
    assert anchor in s
    s=s.replace(anchor,anchor+"\nAdd-Type -Path (Join-Path $PSScriptRoot 'GMJ-ActionCard.cs') -ReferencedAssemblies @('System.dll','System.Windows.Forms.dll','System.Drawing.dll')",1)
    # Existing click handlers and tags are kept; only home and navigation controls change class.
    old="{$b=New-Object Windows.Forms.Button;$b.Text=$s;"
    assert old in s
    s=s.replace(old,"{$b=if($gmjStartTab -and [object]::ReferenceEquals($parent,$gmjStartTab)){New-Object GMJActionCard}else{New-Object Windows.Forms.Button};$b.Text=$s;",1)
    old="$nb=New-Object Windows.Forms.Button;$nb.Text=$entry.Name"
    assert old in s
    s=s.replace(old,"$nb=New-Object GMJActionCard;$nb.Compact=$true;$nb.Text=$entry.Name",1)
    s=s.replace('$gmjMore=New-Object Windows.Forms.Button;','$gmjMore=New-Object GMJActionCard;$gmjMore.Compact=$true;',1)
    s=s.replace("Drawing.Size(206,38)","Drawing.Size(206,34)").replace("Drawing.Size(206,52)","Drawing.Size(206,42)")
    s=s.replace("$control.Size=New-Object Drawing.Size(255,88)","$control.Size=New-Object Drawing.Size(255,68)")
    s=s.replace("$control.Margin=New-Object Windows.Forms.Padding(6)","$control.Margin=New-Object Windows.Forms.Padding(5)")
    s=s.replace("$control.Height=44;","$control.Height=32;")
    s=s.replace("$flow.Padding=New-Object Windows.Forms.Padding(18)","$flow.Padding=New-Object Windows.Forms.Padding(12)")
    s=s.replace("$columns=if($usable -ge 780){3}elseif($usable -ge 520){2}else{1}","$columns=if($usable -ge 1100){4}elseif($usable -ge 810){3}elseif($usable -ge 520){2}else{1}")
    s=s.replace("$cardWidth=[Math]::Max(168,[Math]::Floor($usable/$columns)-12)","$cardWidth=[Math]::Max(180,[Math]::Floor($usable/$columns)-12)")
    s=s.replace("'CENTRAL DE MANUTENÇÃO | Escolha uma tarefa'","'O que você precisa fazer?'")
    s=s.replace("'Mais recursos' 20 245","'Ferramentas e preferências' 20 245")
    # High priority actions appear first, without removing any task.
    anchor="$homeControls=@($gmjStartTab.Controls | Sort-Object Top,Left)"
    assert anchor in s
    s=s.replace(anchor,'''$homeControls=@($gmjStartTab.Controls | Sort-Object Top,Left)
$primaryOrder=@('Reparar Windows','Preparar pendrive','Verificar HD ou SSD','Salvar arquivos','Clonar HD ou SSD','Instalar Windows','Baixar Windows','Disco não aparece?','Limpar computador')
$first=@($homeControls|Where-Object {$_ -is [Windows.Forms.Label]}|Select-Object -First 1)
$primary=@(foreach($name in $primaryOrder){$homeControls|Where-Object {$_ -is [GMJActionCard] -and ($_.Text -split '[\r\n]+')[0] -eq $name}})
$remaining=@($homeControls|Where-Object {$_ -notin $first -and $_ -notin $primary})
$homeControls=@($first)+@($primary)+@($remaining)''',1)
    anchor="  $gmjButtonCount=@($flow.Controls | Where-Object {$_ -is [Windows.Forms.Button]}).Count"
    assert anchor in s
    s=s.replace(anchor,anchor+'''
  $cards=@($flow.Controls|Where-Object {$_ -is [GMJActionCard]})
  if($cards.Count -ne $gmjButtonCount -or $cards.Count -lt 18){throw 'Professional cards missing.'}
  $bitmap=New-Object Drawing.Bitmap(320,68)
  try{$cards[0].DrawToBitmap($bitmap,(New-Object Drawing.Rectangle(0,0,320,68)))}finally{$bitmap.Dispose()}
  Write-Output ('Professional owner-drawn cards: '+$cards.Count)
''',1)
   if n=='payload/Gerar-WinPE.ps1':
    anchor=" Copy-Item -LiteralPath (Join-Path $PSScriptRoot 'GMJ-Recovery.ico') -Destination $app"
    assert anchor in s
    s=s.replace(anchor,anchor+"\n Copy-Item -LiteralPath (Join-Path $PSScriptRoot 'GMJ-ActionCard.cs') -Destination $app",1)
   b=s.encode('utf-8')
  out.writestr(n,b)
 out.writestr('payload/GMJ-ActionCard.cs',card)
print('0.9.7: owner-drawn rounded cards, vector icons, compact navigation, priority task ordering.')
