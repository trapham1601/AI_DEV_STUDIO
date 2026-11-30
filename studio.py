"""AI Dev Studio — Windows/Linux desktop, standard-library Tkinter."""
import datetime, json, os, queue, re, signal, subprocess, sys, threading, uuid, webbrowser
from pathlib import Path
import tkinter as tk
from tkinter import ttk, filedialog, messagebox, colorchooser
from automation import Store, create, now
from premium import Surface, Bubble, icon, rounded_image, mix, contrast_text
from permissions import LABELS, mode
from device import snapshot
from PIL import ImageTk
from integrations import github_status
from research import permissions as research_permissions
from checkpoint import atomic_json, workspace_lock
from orchestrator import HERE, files, safe, read_config

BG='#17181c'; PANEL='#202126'; INPUT='#1b1c20'; BORDER='#35373e'; FG='#eef0f3'; MUTED='#a2a5ae'; ACCENT='#dce9e3'; GREEN='#83c6a5'; SIDE='#131417'
HOME=Path(os.environ.get('LOCALAPPDATA') or Path.home()/'.local/share')/'AI Dev Studio'
ROLES=[('architect','01  Kiến trúc sư'),('coder','02  Lập trình viên'),('debugger','03  Debugger'),('tester','04  Build & Test')]
def worker_command(path):
    if getattr(sys,'frozen',False):
        name='AIStudioWorker.exe' if os.name=='nt' else 'AIStudioWorker'
        exe=Path(sys.executable).parent/'worker'/name
        if not exe.is_file(): raise FileNotFoundError('Thiếu worker: '+str(exe))
        return [str(exe),str(path)]
    return [sys.executable,'-u',str(HERE/'worker.py'),str(path)]

class Pages(ttk.Frame):
    def __init__(self,parent):
        super().__init__(parent); self.rowconfigure(0,weight=1); self.columnconfigure(0,weight=1); self.on_select=lambda page:None; self.current=None
    def add(self,page): page.grid(row=0,column=0,sticky='nsew')
    def select(self,page=None):
        if page is None: return self.current
        page.tkraise(); self.current=page; self.on_select(page)

class Studio(tk.Tk):
    def __init__(self):
        super().__init__(); self.title('AI Dev Studio • 4.3'); self.geometry('1440x900'); self.minsize(1080,690); self.configure(bg=BG)
        self.home=HOME; self.home.mkdir(parents=True,exist_ok=True); self.statefile=self.home/'workspace.json'; self.rootpath=None; self.meta={}; self.proc=None; self.events=queue.Queue(); self.current_op=None; self.current_job=None; self.filepath=None; self.finished=False; self.stop_requested=False; self.buttons=[]
        self.access=tk.StringVar(value='workspace'); self.access_label=tk.StringVar(value='Workspace'); self.last_access='workspace'; self.research_enabled=tk.BooleanVar(value=False); self.research_packages=[]; self.research_artifacts=[]; self.research_label=tk.StringVar(value='Research: Tắt'); self.profile=tk.StringVar(value='balanced'); self.cpu=tk.BooleanVar(); self.allow=tk.BooleanVar(); self.auto=tk.BooleanVar(); self.rounds=tk.StringVar(value='2'); self.calls=tk.StringVar(value='80'); self.status=tk.StringVar(value='Sẵn sàng'); self.project=tk.StringVar(value='Chưa mở workspace'); self.branch=tk.StringVar(value='—'); self.model_labels={}; self.agent_status={}; self.report_status=tk.StringVar(value='Chưa có báo cáo')
        self.model_cache={}; self.model_rows={}; self.schedule_report={}; self.schedule_active=None; self.manual_chain=None; self.auth_busy=False; self.theme_name=tk.StringVar(value='Obsidian Glass'); self.github_label=tk.StringVar(value='GitHub: chưa xác minh'); self.model_badge=tk.StringVar(value='Model: chưa kiểm tra'); self.notification=tk.StringVar(value='Không có thông báo mới'); self.automation_badge=tk.StringVar(value='Không có lịch chạy'); self.changed=tk.StringVar(value='Chưa có thay đổi'); self.schedule_enabled=tk.BooleanVar(value=False); self.prefs=self.home/'preferences-v4.json'; self.store=Store(self.home/'automations.json'); self.store.recover(); self.read_preferences()
        self.surfaces=[]; self.bubbles=[]; self.chat_role='AI Dev Studio'; self.nav_icons={}; self.style_images=[]; self.icon_buttons=[]; self.device_busy=False; self.device_name=tk.StringVar(value='Thiết bị này'); self.device_status=tk.StringVar(value='Chưa kiểm tra'); self.configure(bg=BG); self.style_ui(); self.layout(); self.restore(); self.update_models(); self.refresh_schedule(); self.after(100,self.drain); self.refresh_recent(); self.after(1200,self.initial_check); self.after(2000,self.scheduler_tick); self.protocol('WM_DELETE_WINDOW',self.close)
    def style_ui(self):
        s=ttk.Style(self); s.theme_use('clam')
        s.configure('.',font=('Segoe UI',10),background=BG,foreground=FG,fieldbackground=INPUT,bordercolor=BORDER,lightcolor=BORDER,darkcolor=BORDER)
        s.configure('TFrame',background=BG); s.configure('Panel.TFrame',background=PANEL); s.configure('Side.TFrame',background=SIDE)
        s.configure('TLabel',background=BG,foreground=FG); s.configure('Panel.TLabel',background=PANEL,foreground=FG); s.configure('Side.TLabel',background=SIDE,foreground=FG)
        s.configure('Muted.TLabel',foreground=MUTED); s.configure('Title.TLabel',font=('Segoe UI Variable Display',23,'bold')); s.configure('Section.TLabel',font=('Segoe UI',12,'bold'))
        s.configure('TButton',background=PANEL,foreground=FG,padding=(6,3),borderwidth=0); s.map('TButton',background=[('active',BORDER)],foreground=[('disabled','#686b73')])
        accent_fg='#141414' if sum(int(ACCENT[i:i+2],16) for i in (1,3,5))/3>145 else '#ffffff'; s.configure('Accent.TButton',background=ACCENT,foreground=accent_fg,font=('Segoe UI',10,'bold'),padding=(8,3)); s.map('Accent.TButton',background=[('active',ACCENT),('disabled',PANEL)],foreground=[('disabled','#777c79')])
        s.configure('Nav.TButton',background=SIDE,foreground=MUTED,anchor='w',padding=(10,7)); s.map('Nav.TButton',background=[('active',PANEL)])
        s.configure('Active.Nav.TButton',background=PANEL,foreground=FG,anchor='w',padding=(10,7)); s.map('Active.Nav.TButton',background=[('active',BORDER)])
        s.configure('TCheckbutton',background=BG,foreground=FG); s.map('TCheckbutton',background=[('active',BG)])
        s.configure('Treeview',background=INPUT,fieldbackground=INPUT,foreground=FG,rowheight=26,borderwidth=0); s.configure('Treeview.Heading',background=PANEL,foreground=FG); s.map('Treeview',background=[('selected',BORDER)],foreground=[('selected',FG)])
        s.configure('TCombobox',fieldbackground=INPUT,foreground=FG); s.map('TCombobox',fieldbackground=[('readonly',INPUT)],foreground=[('readonly',FG)])
        s.configure('Brand.TLabel',background=SIDE,foreground=FG,font=('Segoe UI',18,'bold')); s.configure('SideMuted.TLabel',background=SIDE,foreground=MUTED,font=('Segoe UI',9)); s.configure('PanelMuted.TLabel',background=PANEL,foreground=MUTED,font=('Segoe UI',9)); s.configure('PanelTitle.TLabel',background=PANEL,foreground=FG,font=('Segoe UI',13,'bold')); s.configure('PanelGreen.TLabel',background=PANEL,foreground=GREEN,font=('Segoe UI',9)); s.configure('Green.TLabel',foreground=GREEN); s.configure('TProgressbar',background=ACCENT,troughcolor=INPUT); s.configure('Vertical.TScrollbar',background=BORDER,troughcolor=INPUT,arrowcolor=MUTED,borderwidth=0)
        s.configure('Agent.TFrame',background=INPUT); s.configure('AgentTitle.TLabel',background=INPUT,foreground=FG,font=('Segoe UI',9,'bold')); s.configure('AgentMuted.TLabel',background=INPUT,foreground=MUTED,font=('Segoe UI',9))
        # Stretchable anti-aliased button skins, including hovered and selected states.
        self.style_images=getattr(self,'style_images',[])
        for style,outer,base,hover,edge in [('Nav',SIDE,SIDE,PANEL,SIDE),('Active.Nav',SIDE,PANEL,BORDER,BORDER),('T',BG,PANEL,BORDER,BORDER),('Accent',PANEL,ACCENT,ACCENT,ACCENT)]:
            prefix='Premium'+style.replace('.',''); pics=[ImageTk.PhotoImage(rounded_image(32,24,outer,c,edge if c!=SIDE else SIDE,min(8,self.radius),0,False),master=self) for c in (base,hover)]
            self.style_images.extend(pics); element=prefix+'Skin'; layout_style=style+'.TButton' if style!='T' else 'TButton'
            # Existing element names cannot be redefined. Use a unique name per theme refresh.
            self.skin_generation=getattr(self,'skin_generation',0)+1; element+=str(self.skin_generation)
            s.element_create(element,'image',pics[0],('active',pics[1]),border=10,padding=2,sticky='nsew'); s.layout(layout_style,[(element,{'sticky':'nsew','children':[('Button.padding',{'sticky':'nsew','children':[('Button.label',{'sticky':'nsew'})]})]})])
    def surface(self,parent,**kw):
        v=Surface(parent,BG,PANEL,BORDER,self.radius,self.frost,**kw); self.surfaces.append(v); return v
    def label(self,parent,text=None,var=None,**kw): return ttk.Label(parent,text=text,textvariable=var,**kw)
    def button(self,parent,text,command,accent=False,managed=True):
        b=ttk.Button(parent,text=text,command=command,width=0,style='Accent.TButton' if accent else 'TButton'); b.pack(side='left',padx=(0,7),pady=3)
        if managed: self.buttons.append(b)
        key=next((k for needle,k in [('Checkpoint','history'),('Tạm dừng','clock'),('Dừng','clock'),('Gửi','chat'),('Tải','device'),('Làm mới','history'),('Đăng nhập','git'),('Pull','git'),('Push','git'),('Commit','git'),('Mở thư mục','folder'),('Chuỗi mới','plus'),('Chạy','terminal'),('Lịch','clock'),('Research','history')] if needle in text),None)
        if key:
            self.icon_buttons.append((b,key)); pic=icon(key,FG,16); self.nav_icons[b]=pic; b.configure(image=pic,compound='left')
        return b
    def text(self,parent,height=8):
        t=tk.Text(parent,bg=INPUT,fg=FG,insertbackground=FG,selectbackground='#414a46',relief='flat',highlightthickness=1,highlightbackground=BORDER,font=('Consolas',11),height=height,wrap='word',padx=10,pady=8,undo=True); return t
    def layout(self):
        shell=ttk.Frame(self); shell.pack(fill='both',expand=True)
        side=ttk.Frame(shell,style='Side.TFrame',width=210,padding=(12,20)); side.pack(side='left',fill='y'); side.pack_propagate(False)
        brand=ttk.Label(side,text='  Dev Studio',style='Brand.TLabel',compound='left'); brand.pack(anchor='w',padx=8); self.icon_buttons.append((brand,'code'))
        self.label(side,'Workspace',style='SideMuted.TLabel').pack(anchor='w',padx=8,pady=(4,20))
        body=ttk.Frame(shell,padding=(18,14,18,10)); body.pack(side='left',fill='both',expand=True)
        projectbar=ttk.Frame(body); projectbar.pack(fill='x',pady=(0,12))
        self.project_short=tk.StringVar(value='Chưa mở dự án'); self.project.trace_add('write',lambda *_:self.project_short.set(Path(self.project.get()).name if self.rootpath else 'Chưa mở dự án'))
        self.label(projectbar,var=self.project_short,style='Section.TLabel').pack(side='left'); self.label(projectbar,var=self.branch,style='Muted.TLabel').pack(side='left',padx=12)
        self.device_top=ttk.Button(projectbar,text='Thiết bị',command=self.open_device,compound='left'); self.device_top.pack(side='right'); self.icon_buttons.append((self.device_top,'device'))
        self.tabs=Pages(body); self.tabs.pack(fill='both',expand=True)
        self.dash=ttk.Frame(self.tabs); self.code=ttk.Frame(self.tabs); self.gitpage=ttk.Frame(self.tabs); self.term=ttk.Frame(self.tabs); self.settings=ttk.Frame(self.tabs); self.history=ttk.Frame(self.tabs); self.automation=ttk.Frame(self.tabs); self.devicepage=ttk.Frame(self.tabs)
        self.nav={}
        for f,n,i in [(self.dash,'Cuộc trò chuyện','chat'),(self.automation,'Tự động hóa & lịch','clock'),(self.code,'Mã nguồn','code'),(self.gitpage,'GitHub','git'),(self.term,'Terminal','terminal'),(self.history,'Lịch sử','history'),(self.settings,'Model & cài đặt','settings')]:
            self.tabs.add(f); btn=ttk.Button(side,text='  '+n,style='Nav.TButton',compound='left',command=lambda page=f:self.tabs.select(page)); btn.pack(fill='x',pady=2); self.nav[f]=btn; self.icon_buttons.append((btn,i))
        self.tabs.add(self.devicepage); self.device_button=ttk.Button(side,textvariable=self.device_name,style='Nav.TButton',compound='left',command=self.open_device); self.device_button.pack(side='bottom',fill='x',pady=(8,0)); self.icon_buttons.append((self.device_button,'device')); self.nav[self.devicepage]=self.device_button
        self.tabs.on_select=lambda selected:[btn.configure(style='Active.Nav.TButton' if page==selected else 'Nav.TButton') for page,btn in self.nav.items()]; self.tabs.select(self.dash)
        self.label(side,'DỰ ÁN',style='SideMuted.TLabel').pack(anchor='w',padx=8,pady=(22,6))
        for name,action,key in [('Mở thư mục',self.open_folder,'folder'),('Clone GitHub',self.clone_dialog,'git'),('Workspace cũ',self.open_existing,'history')]:
            btn=ttk.Button(side,text='  '+name,style='Nav.TButton',command=action,compound='left'); btn.pack(fill='x',pady=2); self.buttons.append(btn); self.icon_buttons.append((btn,key))
        self.label(side,'PHIÊN GẦN ĐÂY',style='SideMuted.TLabel').pack(anchor='w',padx=8,pady=(18,6))
        self.recent=tk.Listbox(side,bg=SIDE,fg=FG,selectbackground=PANEL,selectforeground=FG,relief='flat',highlightthickness=0,font=('Segoe UI',10),height=5); self.recent.bind('<Double-Button-1>',self.open_recent)
        self.label(side,var=self.github_label,style='SideMuted.TLabel',wraplength=195).pack(side='bottom',anchor='w',padx=7,pady=6)
        self.label(side,var=self.model_badge,style='SideMuted.TLabel',wraplength=195).pack(side='bottom',anchor='w',padx=7,pady=3); self.recent.pack(fill='both',expand=True)
        # Inspector keeps agents and scheduling out of the conversation stream.
        self.inspector_shell=self.surface(self.dash,width=284); self.inspector_shell.pack(side='right',fill='y',padx=(12,0)); self.inspector=self.inspector_shell.content
        self.label(self.inspector,'Tổng quan',style='PanelTitle.TLabel').pack(anchor='w',pady=(0,8))
        def section(title,key):
            row=ttk.Frame(self.inspector,style='Panel.TFrame'); row.pack(fill='x',pady=(10,4)); label=self.label(row,title,style='Panel.TLabel',compound='left',font=('Segoe UI',10,'bold')); label.pack(side='left'); self.icon_buttons.append((label,key)); return row
        section('Đội AI','layers')
        self.label(self.inspector,var=self.model_badge,style='PanelMuted.TLabel').pack(anchor='w',pady=(0,4))
        agents=ttk.Frame(self.inspector,style='Panel.TFrame'); agents.pack(fill='x'); agents.columnconfigure((0,1),weight=1,uniform='agents')
        self.agent_installed={}; self.agent_surfaces=[]
        for idx,(key,title) in enumerate(ROLES):
            tile=Surface(agents,PANEL,INPUT,BORDER,min(self.radius,14),self.frost,width=104,height=105); tile.grid(row=idx//2,column=idx%2,sticky='nsew',padx=1,pady=2); self.agent_surfaces.append(tile); tile.content.configure(style='Agent.TFrame'); tile.inset=9; cell=tile.content
            self.label(cell,title[4:],style='AgentTitle.TLabel',wraplength=108).pack(anchor='w'); m=tk.StringVar(); self.model_labels[key]=m; self.label(cell,var=m,style='AgentMuted.TLabel',wraplength=106).pack(anchor='w'); v=tk.StringVar(value='Chờ'); self.agent_status[key]=v; self.label(cell,var=v,style='AgentMuted.TLabel').pack(anchor='w'); installed=tk.StringVar(value='Chưa kiểm tra'); self.agent_installed[key]=installed; self.label(cell,var=installed,style='AgentMuted.TLabel').pack(anchor='w')
        section('GitHub','git'); self.label(self.inspector,var=self.github_label,style='PanelMuted.TLabel',wraplength=230).pack(anchor='w'); ttk.Button(self.inspector,text='Mở GitHub',command=lambda:self.tabs.select(self.gitpage)).pack(fill='x',pady=3)
        section('Thay đổi & Research','globe'); self.label(self.inspector,var=self.changed,style='PanelMuted.TLabel',wraplength=230).pack(anchor='w'); self.label(self.inspector,var=self.research_label,style='PanelMuted.TLabel',wraplength=230).pack(anchor='w',pady=3); ttk.Button(self.inspector,text='Nguồn & kiểm chứng',command=self.show_sources).pack(fill='x')
        section('Lịch & thông báo','bell'); self.label(self.inspector,var=self.automation_badge,style='Panel.TLabel',wraplength=230).pack(anchor='w'); self.label(self.inspector,var=self.notification,style='PanelMuted.TLabel',wraplength=230).pack(anchor='w',pady=4); ttk.Button(self.inspector,text='Mở lịch nhiệm vụ',command=lambda:self.tabs.select(self.automation)).pack(fill='x')
        section('Thiết bị','device'); self.hardware_quick=tk.StringVar(value='Đang kiểm tra'); self.label(self.inspector,var=self.hardware_quick,style='PanelMuted.TLabel',wraplength=230).pack(anchor='w'); ttk.Button(self.inspector,text='Hồ sơ thiết bị',command=self.open_device).pack(fill='x',pady=3)
        main=ttk.Frame(self.dash); main.pack(side='left',fill='both',expand=True)
        header=ttk.Frame(main); header.pack(fill='x'); self.label(header,'Cuộc trò chuyện',style='Section.TLabel').pack(side='left'); self.button(header,'＋ Mới',self.new_chat).pack(side='left',padx=8); self.button(header,'Chuỗi mới',self.new_schedule); panelbtn=self.button(header,'Panel',self.toggle_inspector,managed=False); panelbtn.pack(side='right'); self.icon_buttons.append((panelbtn,'panel')); self.label(header,var=self.report_status,style='Muted.TLabel').pack(side='right',padx=8)
        feed_shell=self.surface(main); feed_shell.pack(fill='both',expand=True,pady=(8,4)); feed=feed_shell.content; self.activity=self.text(feed,5); self.activity.configure(font=('Segoe UI',11),state='disabled',wrap='word',highlightthickness=0,bg=PANEL,padx=20,pady=14,spacing1=4,spacing3=8); self.activity.pack(side='left',fill='both',expand=True); sy=ttk.Scrollbar(feed,command=self.activity.yview); sy.pack(side='right',fill='y');
        def scroll_feed(lo,hi):
            sy.set(lo,hi)
            if float(lo)<=0 and float(hi)>=1: sy.pack_forget()
            elif not sy.winfo_manager(): sy.pack(side='right',fill='y')
        self.activity.configure(yscrollcommand=scroll_feed)
        self.activity.tag_configure('user',lmargin1=25,lmargin2=25,rmargin=12,background=INPUT,spacing1=10,spacing3=12); self.activity.tag_configure('bubble',justify='right',rmargin=8,spacing1=4,spacing3=14); self.activity.tag_configure('ai_bubble',justify='left',lmargin1=8,lmargin2=8,spacing1=4,spacing3=12); self.activity.tag_configure('user_header',justify='right',rmargin=9,foreground=ACCENT,font=('Segoe UI',10,'bold'),spacing1=8); self.activity.tag_configure('ai_header',lmargin1=8,foreground=ACCENT,font=('Segoe UI',10,'bold'),spacing1=9); self.activity.bind('<Configure>',lambda e:self.resize_bubbles()); self.activity.tag_configure('role',foreground=GREEN,font=('Segoe UI',11,'bold')); self.activity.tag_configure('tool',foreground=MUTED,font=('Segoe UI',9)); self.activity.tag_configure('heading',font=('Segoe UI',19,'bold'))
        self.chat_line('Bạn muốn xây dựng gì?', 'heading'); self.chat_line('Mở dự án, giao việc cho đội AI hoặc tạo một chuỗi nhiệm vụ tự động. ','tool')
        self.composer_shell=self.surface(main,height=180); self.composer_shell.pack(fill='x',pady=(4,0)); composer=self.composer_shell.content; self.label(composer,'Nhập yêu cầu  •  Ctrl + Enter',style='PanelMuted.TLabel').pack(anchor='w',padx=5); self.task=self.text(composer,2); self.task.configure(font=('Segoe UI',11),highlightthickness=0,bg=PANEL); self.task.pack(fill='x',pady=(0,5))
        controls=ttk.Frame(composer,style='Panel.TFrame'); controls.pack(fill='x'); self.access_button=self.button(controls,'Workspace',self.permission_menu,managed=False); self.access_button.configure(textvariable=self.access_label); self.icon_buttons.append((self.access_button,'shield')); self.research_button=self.button(controls,'Research',self.research_dialog,managed=False); self.icon_buttons.append((self.research_button,'globe')); self.test_button=self.button(controls,'Test',self.toggle_advanced,managed=False); self.icon_buttons.append((self.test_button,'terminal')); self.button(controls,'Checkpoint',self.resume_dialog); self.stopbutton=self.button(controls,'Ⅱ Dừng',self.stop,managed=False); self.stopbutton.configure(state='disabled'); self.sendbutton=self.button(controls,'Gửi',self.run_agents,True); self.sendbutton.pack(side='right',padx=0); self.icon_buttons.append((self.sendbutton,'send'))
        extra=ttk.Frame(composer,style='Panel.TFrame'); extra.pack(fill='x'); self.label(extra,'AI Dev Studio',style='PanelMuted.TLabel').pack(side='left',padx=4); self.button(extra,'Chat AI',self.chat_dialog); self.label(extra,var=self.research_label,style='PanelMuted.TLabel').pack(side='right')
        self.advanced=ttk.Frame(composer,padding=(0,5)); self.label(self.advanced,'Lệnh kiểm thử (JSON argv)',style='Muted.TLabel').pack(anchor='w'); self.test=ttk.Entry(self.advanced); self.test.pack(fill='x',pady=3)
        flags=ttk.Frame(self.advanced); flags.pack(fill='x'); self.allow_widget=ttk.Checkbutton(flags,text='Terminal (không sandbox)',variable=self.allow); self.allow_widget.pack(side='left'); self.auto_widget=ttk.Checkbutton(flags,text='Tự push khi test đạt',variable=self.auto); self.auto_widget.pack(side='left',padx=12)
        self.label(self.advanced,'Ví dụ: ["python", "-m", "pytest"]  •  Không test = chưa xác minh',style='Muted.TLabel').pack(anchor='w')
        self.permission_summary=tk.StringVar(); self.label(main,var=self.permission_summary,style='Muted.TLabel').pack(anchor='w',pady=5)
        def update_permission(*_): self.access_label.set(LABELS[self.access.get()]+' ▾'); self.permission_summary.set(LABELS[self.access.get()]+'  ·  Terminal: '+('Bật' if self.allow.get() else 'Tắt')+'   /   Auto push: '+('Bật' if self.auto.get() else 'Tắt')+'   /   Research: '+('Bật' if self.research_enabled.get() else 'Tắt'))
        self.access.trace_add('write',update_permission); self.allow.trace_add('write',update_permission); self.auto.trace_add('write',update_permission); self.research_enabled.trace_add('write',update_permission); update_permission()
        self.task.bind('<Control-Return>',lambda e:(self.run_agents(),'break')[1] if not self.proc else 'break')
        codebar=ttk.Frame(self.code); codebar.pack(fill='x'); self.button(codebar,'Làm mới',self.refresh_files); self.button(codebar,'Lưu file',self.save_file); self.label(codebar,'Chỉ chỉnh sửa workspace AI',style='Muted.TLabel').pack(side='right'); split=ttk.Panedwindow(self.code,orient='horizontal'); split.pack(fill='both',expand=True,pady=8)
        left=ttk.Frame(split); right=ttk.Frame(split); split.add(left,weight=1); split.add(right,weight=3); self.tree=ttk.Treeview(left,show='tree',selectmode='browse'); self.tree.pack(side='left',fill='both',expand=True); sy=ttk.Scrollbar(left,command=self.tree.yview); sy.pack(side='right',fill='y'); self.tree.configure(yscrollcommand=sy.set); self.tree.bind('<<TreeviewSelect>>',self.read_file); self.editor=self.text(right); self.editor.configure(wrap='none'); self.editor.pack(fill='both',expand=True)
        self.label(self.gitpage,'Đồng bộ mã nguồn',style='Title.TLabel').pack(anchor='w'); self.gitinfo=tk.StringVar(value='Chưa có Git workspace'); self.label(self.gitpage,var=self.gitinfo,style='Muted.TLabel').pack(anchor='w',pady=8)
        gb=ttk.Frame(self.gitpage); gb.pack(fill='x'); self.button(gb,'Diff / Status',lambda:self.git_action('review')); self.button(gb,'Commit',lambda:self.git_action('commit')); self.button(gb,'Push',lambda:self.git_action('push')); self.button(gb,'Pull --ff-only',lambda:self.git_action('pull')); self.button(gb,'Tạo Pull Request',lambda:self.git_action('pr')); self.button(gb,'Đăng nhập GitHub',self.auth_help); self.button(gb,'Xác minh',self.refresh_github,managed=False)
        self.label(self.gitpage,var=self.github_label,style='Green.TLabel').pack(anchor='w',pady=5)
        self.label(self.gitpage,'Commit / PR title').pack(anchor='w',pady=(8,2)); self.titleentry=ttk.Entry(self.gitpage); self.titleentry.insert(0,'AI Dev Studio update'); self.titleentry.pack(fill='x'); self.gitout=self.text(self.gitpage); self.gitout.pack(fill='both',expand=True,pady=8); self.gitout.configure(state='disabled')
        self.log=self.text(self.term); self.log.pack(fill='both',expand=True); self.log.configure(state='disabled'); self.label(self.term,'Terminal: nhập argv JSON (không phải shell script)').pack(anchor='w',pady=(8,0)); tb=ttk.Frame(self.term); tb.pack(fill='x'); self.cmd=ttk.Entry(tb); self.cmd.pack(side='left',fill='x',expand=True,padx=(0,8)); self.cmd.insert(0,'["python", "--version"]'); self.button(tb,'Chạy lệnh',self.manual_command)
        self.label(self.settings,'Model & giao diện',style='Title.TLabel').pack(anchor='w'); f=ttk.Frame(self.settings); f.pack(fill='x',pady=12); self.label(f,'Profile').pack(side='left',padx=(0,8)); c=ttk.Combobox(f,textvariable=self.profile,values=['lite','balanced','power'],state='readonly',width=16); c.pack(side='left'); c.bind('<<ComboboxSelected>>',lambda e:(self.update_models(),self.refresh_models())); self.buttons.append(c); ttk.Checkbutton(f,text='CPU only',variable=self.cpu).pack(side='left',padx=16)
        self.modelsummary=tk.StringVar(); self.label(self.settings,var=self.modelsummary).pack(anchor='w',pady=8); f=ttk.Frame(self.settings); f.pack(fill='x'); self.label(f,'Vòng sửa lỗi (1–5)').pack(side='left'); ttk.Entry(f,textvariable=self.rounds,width=5).pack(side='left',padx=8); self.label(f,'Giới hạn lượt model (10–300)').pack(side='left'); ttk.Entry(f,textvariable=self.calls,width=7).pack(side='left',padx=8)
        f=ttk.Frame(self.settings); f.pack(fill='x',pady=14); self.button(f,'Tải model thiếu',lambda:self.launch('setup'),True); self.button(f,'Làm mới trạng thái',self.refresh_models); self.button(f,'Kiểm thử AI',lambda:self.launch('check')); self.button(f,'Tải Ollama',lambda:webbrowser.open('https://ollama.com/download/windows'))
        self.build_model_table(); self.build_theme_controls(); self.build_schedule(); self.build_device(); self.hardware=tk.StringVar(); self.label(self.devicepage,var=self.hardware,style='Muted.TLabel').pack(anchor='w',pady=8); self.hardware_tick(); self.refresh_icons()
        hb=ttk.Frame(self.history); hb.pack(fill='x'); self.button(hb,'Làm mới báo cáo',self.load_reports); self.button(hb,'Mở thư mục dữ liệu',self.open_data); self.button(hb,'Tiếp tục checkpoint',self.resume_dialog); self.report=self.text(self.history); self.report.pack(fill='both',expand=True); self.report.configure(state='disabled')
        foot=ttk.Frame(self,padding=(22,6)); foot.pack(fill='x'); self.label(foot,var=self.status).pack(side='left'); self.label(foot,var=self.notification,style='Muted.TLabel').pack(side='right')
    def refresh_icons(self):
        self.nav_icons={}
        self.icon_buttons=[(b,n) for b,n in self.icon_buttons if b.winfo_exists()]
        for button,name in self.icon_buttons:
            color=('#141414' if sum(int(ACCENT[i:i+2],16) for i in (1,3,5))/3>145 else '#ffffff') if button.cget('style')=='Accent.TButton' else FG; pic=icon(name,color,18 if button in self.nav.values() else 16); self.nav_icons[button]=pic; button.configure(image=pic,compound='left')
    def build_device(self):
        self.label(self.devicepage,'Thiết bị của bạn',style='Title.TLabel').pack(anchor='w',pady=(4,6)); self.label(self.devicepage,'Hồ sơ phần cứng và công cụ phát triển',style='Muted.TLabel').pack(anchor='w')
        bar=ttk.Frame(self.devicepage); bar.pack(fill='x',pady=12); self.button(bar,'Làm mới thông tin',self.refresh_device,True,managed=False); self.button(bar,'Mở thư mục dữ liệu',self.open_data,managed=False)
        self.label(self.devicepage,var=self.device_status,style='Muted.TLabel').pack(anchor='w'); self.device_shell=self.surface(self.devicepage); self.device_shell.pack(fill='both',expand=True,pady=8); self.device_text=self.text(self.device_shell.content); self.device_text.configure(font=('Segoe UI',11),highlightthickness=0,bg=PANEL,state='disabled',spacing1=4,spacing3=5); self.device_text.pack(fill='both',expand=True)
        self.device_text.tag_configure('heading',font=('Segoe UI',14,'bold')); self.device_name.set('  '+__import__('socket').gethostname()[:23])
    def open_device(self):
        self.tabs.select(self.devicepage); self.refresh_device()
    def refresh_device(self):
        if self.device_busy:return
        self.device_busy=True; self.device_status.set('Đang đọc cấu hình thiết bị…')
        def work():
            try: self.events.put(('device',snapshot(self.home)))
            except Exception as e: self.events.put(('device',{'error':str(e)}))
        threading.Thread(target=work,daemon=True).start()
    def show_device(self,d):
        if 'error' in d:self.device_status.set('Không đọc được: '+d['error']);return
        self.device_status.set('Cập nhật lúc '+datetime.datetime.now().strftime('%H:%M:%S')); self.device_name.set('  '+d['name'][:23]); self.device_text.configure(state='normal'); self.device_text.delete('1.0','end')
        def section(title,body):self.device_text.insert('end',title+'\n','heading'); self.device_text.insert('end',body+'\n\n')
        gb=lambda n:f'{n/2**30:.1f} GiB'; section('▣  '+d['name'],d['os']); section('CPU',d['cpu']+'\nNhân vật lý: '+str(d['physical'] or 'Chưa xác minh')+'  ·  Luồng: '+str(d['logical'] or 'Chưa xác minh')); m=d['ram']; section('RAM',f"{gb(m['total'])} tổng · {gb(m['available'])} khả dụng" if m else 'Chưa xác minh'); section('GPU / VRAM','\n'.join(g['name']+'  ·  VRAM: '+g['vram']+'  ·  Driver: '+g['driver'] for g in d['gpu']) or 'Không phát hiện được GPU bằng công cụ hiện có'); disk=d['disk']; section('Ổ đĩa dữ liệu',f"{gb(disk['free'])} trống / {gb(disk['total'])} tổng\n{disk['path']}" if disk else 'Chưa xác minh'); section('Công cụ phát triển','\n'.join(k+'  ·  '+v for k,v in d['tools'].items())); self.device_text.configure(state='disabled')
    def new_chat(self):
        if self.proc:return
        self.activity.configure(state='normal'); self.activity.delete('1.0','end'); self.bubbles=[]; self.activity.configure(state='disabled'); self.task.delete('1.0','end'); self.chat_line('Bạn muốn xây dựng gì?','heading'); self.chat_line('Nhập yêu cầu hoặc tạo chuỗi tự động từ trang Lịch.','tool'); self.task.focus_set()
    def bubble_colors(self,role):
        if role=='user':
            fill=mix(ACCENT,'#452282',.40) if contrast_text(PANEL)=='#ffffff' else ACCENT
            return (PANEL,fill,mix(fill,'#ffffff',.18),contrast_text(fill))
        return (PANEL,INPUT,BORDER,FG)
    def chat_line(self,text,tag='body'):
        if not text.strip():return
        if tag in ('user','body','answer') and len(text)>1800:
            for start in range(0,len(text),1800):self.chat_line(text[start:start+1800],tag)
            return
        self.activity.configure(state='normal')
        if tag in ('user','body','answer'):
            role='user' if tag=='user' else 'assistant'; label='Bạn' if role=='user' else self.chat_role
            self.activity.insert('end',('●  ' if role=='user' else '✦  ')+label+'  ·  '+datetime.datetime.now().strftime('%H:%M')+'\n','user_header' if role=='user' else 'ai_header')
            b=Bubble(self.activity,text,self.bubble_colors(role),self.radius,self.frost,role); self.bubbles.append(b); start=self.activity.index('end-1c'); self.activity.window_create('end',window=b,padx=4,pady=2); self.activity.insert('end','\n'); self.activity.tag_add('bubble' if role=='user' else 'ai_bubble',start,'end-1c')
        else:self.activity.insert('end',text+'\n',tag)
        if len(self.bubbles)>250:
            self.activity.delete('1.0','50.0'); self.bubbles=[b for b in self.bubbles if b.winfo_exists()]
        self.activity.see('end'); self.activity.configure(state='disabled')
    def resize_bubbles(self):
        if getattr(self,'bubble_resize_pending',False):return
        self.bubble_resize_pending=True
        def resize():
            self.bubble_resize_pending=False; self.bubbles=[b for b in self.bubbles if b.winfo_exists()]
            for b in self.bubbles:b.resize()
        self.after_idle(resize)
    def feed_log(self,s):
        if not s.strip(): return
        if s.startswith(' TOOL') or s.startswith('──') or s.startswith('Downloading'):
            self.chat_line(s[:350],'tool'); self.log_output_mode=s.startswith(' TOOL'); return
        m=re.fullmatch(r'=== (\w+) ===',s)
        if m:
            self.chat_role={'ARCHITECT':'Kiến trúc sư','CODER':'Lập trình viên','DEBUGGER':'Debugger','TESTER':'Build & Test','RESEARCHER':'Research Agent','AUDITOR':'Evidence Auditor','VERIFIER':'Final Verifier'}.get(m[1],m[1]); self.log_output_mode=False; self.chat_line('◆  '+self.chat_role,'role'); return
        if self.current_op not in ('run','chat'):self.chat_line(s[:250],'tool')
        # AI summaries arrive as structured events. Raw command stdout stays in Terminal.
    def toggle_inspector(self):
        if self.inspector_shell.winfo_manager(): self.inspector_shell.pack_forget()
        else: self.inspector_shell.pack(side='right',fill='y',padx=(12,0),before=self.dash.winfo_children()[1])
    def refresh_recent(self):
        self.recent.delete(0,'end'); self.recent_jobs=[]
        for p in sorted((self.home/'jobs').glob('*/request.json'),reverse=True):
            try: r=json.loads(p.read_text(encoding='utf-8'))
            except (OSError,ValueError): continue
            if r.get('op') not in ('run','chat'): continue
            self.recent_jobs.append(p.parent); self.recent.insert('end',(r.get('task') or r.get('prompt') or '')[:42]);
            if len(self.recent_jobs)>=25: break
    def open_recent(self,event=None):
        sel=self.recent.curselection()
        if not sel or self.proc: return
        job=self.recent_jobs[sel[0]]; r=json.loads((job/'request.json').read_text(encoding='utf-8')); self.tabs.select(self.dash); self.activity.configure(state='normal'); self.activity.delete('1.0','end'); self.bubbles=[]; self.activity.configure(state='disabled'); self.chat_line(r.get('task') or r.get('prompt') or '', 'user')
        if (job/'report.json').exists():
            report=json.loads((job/'report.json').read_text(encoding='utf-8')); self.chat_line('Kết quả: '+report.get('status',''),'role')
            for a in report.get('stages',[]): self.chat_role=a['role']; self.chat_line(a['summary'],'answer')
        elif (job/'transcript.txt').exists():
            self.chat_role='AI Dev Studio'; self.chat_line((job/'transcript.txt').read_text(encoding='utf-8',errors='replace')[-6000:],'answer')
        self.chat_line('Phiên đã lưu · để chạy tiếp, dùng Checkpoint.','tool')
    def initial_check(self):
        self.refresh_github(); self.refresh_models()
    def refresh_models(self):
        if not self.proc:
            self.model_cache.clear(); self.render_models(); self.launch('inventory')
    def build_model_table(self):
        table=ttk.Frame(self.settings,style='Panel.TFrame',padding=12); table.pack(fill='x',pady=(0,12)); self.label(table,'Model trên máy này',style='PanelTitle.TLabel').pack(anchor='w',pady=(0,8))
        for role,title in ROLES:
            row=ttk.Frame(table,style='Panel.TFrame'); row.pack(fill='x',pady=4); name=tk.StringVar(); status=tk.StringVar(value='Chưa kiểm tra'); progress=tk.DoubleVar(value=0)
            self.label(row,var=name,style='Panel.TLabel',width=28).pack(side='left'); self.label(row,var=status,style='PanelMuted.TLabel',width=29).pack(side='left'); ttk.Progressbar(row,variable=progress,maximum=100,length=95).pack(side='left',padx=6); self.button(row,'Tải',lambda k=role:self.launch('setup',model_name=self.model_labels[k].get())); self.model_rows[role]=(name,status,progress)
    def render_models(self):
        if not self.model_rows:return
        ready=0
        for role,(n,s,p) in self.model_rows.items():
            name=self.model_labels[role].get(); n.set(name); d=self.model_cache.get(name,{}); state=d.get('state'); ready+=state=='installed'; s.set({'installed':'✓ Đã cài · %.2f GB'%(d.get('size',0)/1e9),'missing':'Chưa cài','blocked':'Không phải model local','unknown':'Chưa xác minh'}.get(state,'Chưa kiểm tra')); p.set(100 if state=='installed' else 0)
            if role in self.agent_installed: self.agent_installed[role].set({'installed':'● Đã cài','missing':'○ Chưa cài','blocked':'! Không local'}.get(state,'? Chưa rõ'))
        self.model_badge.set(f'Model: {ready}/4 đã xác minh' if self.model_cache else 'Model: chưa kiểm tra')
    def download_event(self,e):
        for role,(_,status,p) in self.model_rows.items():
            if self.model_labels[role].get()!=e['name']: continue
            total=e.get('total',0); completed=e.get('completed',0); pct=100*completed/total if total else 0; p.set(min(100,pct)); status.set(f'Đang tải blob {pct:.0f}%' if total else e['status']); self.status.set(e['name']+' · '+status.get())
    def refresh_github(self):
        if self.auth_busy:return
        self.auth_busy=True; self.github_label.set('GitHub: đang xác minh…')
        threading.Thread(target=lambda:self.events.put(('auth',github_status())),daemon=True).start()
    def auth_help(self):
        import shutil
        if not shutil.which('gh'): return messagebox.showinfo('GitHub','Cài GitHub CLI từ https://cli.github.com/ trước.')
        if not messagebox.askyesno('GitHub','Mở đăng nhập GitHub CLI trong terminal và trình duyệt? Sau khi xong, trạng thái sẽ được xác minh lại.'): return
        if os.name=='nt':
            # New visible console for device-code instructions; no credentials captured.
            try:
                p=subprocess.Popen(['gh','auth','login','--hostname','github.com','--web','--git-protocol','https'],creationflags=subprocess.CREATE_NEW_CONSOLE)
            except OSError as e: return messagebox.showerror('GitHub',str(e))
            def wait():
                if p.wait()==0: subprocess.run(['gh','auth','setup-git'],capture_output=True,creationflags=subprocess.CREATE_NO_WINDOW)
                self.events.put(('auth',github_status()))
            self.auth_busy=True; self.github_label.set('GitHub: đang đăng nhập…'); threading.Thread(target=wait,daemon=True).start()
        else: messagebox.showinfo('GitHub','Mở terminal: gh auth login --web --git-protocol https\nSau đó: gh auth setup-git\nBấm Xác minh.')
    def build_schedule(self):
        self.label(self.automation,'Tự động hóa',style='Title.TLabel').pack(anchor='w'); self.label(self.automation,'Chuỗi công việc tuần tự · lên lịch theo giờ máy · lưu checkpoint từng bước',style='Muted.TLabel').pack(anchor='w',pady=(4,12))
        bar=ttk.Frame(self.automation); bar.pack(fill='x'); self.button(bar,'＋ Chuỗi mới',self.new_schedule,True); self.button(bar,'Chạy ngay',self.run_schedule_now); self.button(bar,'Tạm hoãn lịch',self.hold_schedule); self.button(bar,'Xóa lịch',self.remove_schedule); self.button(bar,'Tiếp tục checkpoint',self.resume_dialog); ttk.Checkbutton(self.automation,text='Bật bộ lập lịch khi ứng dụng đang mở',variable=self.schedule_enabled,command=self.save_preferences).pack(anchor='w',pady=8)
        self.schedule_tree=ttk.Treeview(self.automation,columns=('name','due','repeat','progress','state'),show='headings',height=9,selectmode='browse'); self.schedule_tree.pack(fill='x',pady=8)
        for col,title,width in [('name','Chuỗi nhiệm vụ',230),('due','Lịch chạy',170),('repeat','Lặp',70),('progress','Bước',65),('state','Trạng thái',135)]: self.schedule_tree.heading(col,text=title); self.schedule_tree.column(col,width=width,stretch=col=='name')
        self.schedule_tree.bind('<<TreeviewSelect>>',lambda e:self.show_schedule()); self.schedule_detail=self.text(self.automation,8); self.schedule_detail.pack(fill='both',expand=True); self.schedule_detail.configure(state='disabled')
        self.label(self.automation,'Khi lỗi: dừng chuỗi. Không chạy lại lệnh có tác dụng phụ nếu chưa xác nhận. Ứng dụng phải đang mở.',style='Muted.TLabel',wraplength=800).pack(anchor='w',pady=8)
    def new_schedule(self):
        if self.proc or not self.rootpath:return messagebox.showwarning('Lịch','Mở workspace và chờ worker rảnh trước.')
        w=tk.Toplevel(self); w.title('Chuỗi tự động mới'); w.geometry('750x700'); w.configure(bg=BG); w.transient(self); w.grab_set(); box=ttk.Frame(w,padding=20); box.pack(fill='both',expand=True)
        self.label(box,'Thiết lập chuỗi nhiệm vụ',style='Title.TLabel').pack(anchor='w'); self.label(box,'Workspace: '+self.rootpath.name,style='Muted.TLabel').pack(anchor='w')
        name=ttk.Entry(box); name.insert(0,'Kiểm tra và cải tiến dự án'); self.label(box,'Tên chuỗi').pack(anchor='w',pady=(10,2)); name.pack(fill='x'); self.label(box,'Mỗi bước là một yêu cầu đầy đủ, ngăn cách bằng một dòng ---').pack(anchor='w',pady=(10,2)); steps=self.text(box,8); steps.pack(fill='both',expand=True); steps.insert('1.0','Phân tích dự án và lập tài liệu kiến trúc.\n---\nSửa các lỗi được phát hiện.\n---\nRà soát, tối ưu và kiểm tra lại dự án.')
        f=ttk.Frame(box); f.pack(fill='x',pady=8); self.label(f,'Ngày giờ (YYYY-MM-DD HH:MM)').pack(side='left'); due=ttk.Entry(f,width=20); due.insert(0,now().strftime('%Y-%m-%d %H:%M')); due.pack(side='left',padx=8); repeat=tk.StringVar(value='once'); ttk.Combobox(f,textvariable=repeat,values=['once','daily','weekly'],state='readonly',width=10).pack(side='left')
        research_on=tk.BooleanVar(value=self.research_enabled.get()); ttk.Checkbutton(box,text='Research & Evidence Audit (quyền tải/cài theo cấu hình Research hiện tại)',variable=research_on).pack(anchor='w'); allow=tk.BooleanVar(value=self.allow.get()); push=tk.BooleanVar(value=self.auto.get()); ttk.Checkbutton(box,text='Cho phép terminal (quyền OS, không sandbox)',variable=allow).pack(anchor='w'); ttk.Checkbutton(box,text='Commit/push nhánh AI khi test đạt ở mỗi bước',variable=push).pack(anchor='w'); self.label(box,'Chế độ quyền: '+LABELS[self.access.get()],style='Muted.TLabel').pack(anchor='w'); self.label(box,'Lệnh test chung (JSON argv, bỏ trống = chỉ AI review)').pack(anchor='w'); test=ttk.Entry(box); test.insert(0,self.test.get() if self.access.get()!='readonly' else ''); test.pack(fill='x')
        def save():
            try:
                cmd=self.argv(test.get()) if test.get().strip() else None; rounds=int(self.rounds.get()); calls=int(self.calls.get()); req=dict(root=str(self.rootpath),meta=dict(self.meta),profile=self.profile.get(),cpu=self.cpu.get(),allow_commands=allow.get(),auto_push=push.get(),test=cmd,rounds=rounds,max_calls=calls,**self.research_request(research_on.get()))
                research_permissions(req)
                if not 1<=rounds<=5 or not 10<=calls<=300 or cmd and not allow.get() or push.get() and (not cmd or not self.meta.get('remote') or not self.meta.get('branch')): raise ValueError('Quyền, test, Git hoặc giới hạn không hợp lệ.')
                arr=[x.strip() for x in re.split(r'(?m)^\s*---\s*$',steps.get('1.0','end-1c')) if x.strip()]; x=create(name.get(),arr,req,due.get(),repeat.get()); x['cycle_due']=x['due']
                if not messagebox.askyesno('Cấp quyền tự động',f'Cho phép chạy {len(arr)} bước theo lịch trên {self.rootpath.name}?\nTerminal: {allow.get()} | Push: {push.get()} | Research: {research_on.get()}\nChế độ: {LABELS[self.access.get()]}. Full Access không cần danh sách; Workspace cần danh sách.\nChế độ chỉ đọc không sửa file; terminal nếu bật không sandbox. Lịch lặp sẽ dùng quyền đã lưu.',parent=w):return
                self.store.add(x); self.refresh_schedule(); self.notify('Đã tạo lịch: '+x['name']); w.destroy()
            except Exception as e: messagebox.showerror('Lịch',str(e),parent=w)
        ttk.Button(box,text='Lưu lịch',style='Accent.TButton',command=save).pack(anchor='e',pady=10)
    def selected_schedule(self):
        sel=self.schedule_tree.selection(); return next((x for x in self.store.items if sel and x['id']==sel[0]),None)
    def refresh_schedule(self):
        sel=self.schedule_tree.selection(); self.schedule_tree.delete(*self.schedule_tree.get_children()); labels={'queued':'Chờ lịch','running':'Đang chạy','blocked':'Cần xử lý','held':'Tạm hoãn','done':'Hoàn tất'}
        for x in self.store.items:
            self.schedule_tree.insert('','end',iid=x['id'],values=(x['name'],x['due'][:16].replace('T',' '),x['repeat'],f"{min(x['index']+1,len(x['steps']))}/{len(x['steps'])}",labels.get(x['state'],x['state'])))
        if sel and self.schedule_tree.exists(sel[0]): self.schedule_tree.selection_set(sel[0])
        queued=sorted([x for x in self.store.items if x['state']=='queued'],key=lambda x:x['due']); active=next((x for x in self.store.items if x['state']=='running'),None); self.automation_badge.set((active['name']+' · '+active['message']) if active else (f"{len(queued)} lịch chờ\nTiếp: {queued[0]['due'][:16].replace('T',' ')}" if queued else 'Không có lịch chờ')); self.show_schedule()
    def show_schedule(self):
        x=self.selected_schedule()
        if not x:return
        text=x['name']+'\n'+x['message']+'\nWorkspace: '+x['request']['root']+'\n\n'+'\n\n'.join(f"{'✓' if i<x['index'] else '→' if i==x['index'] else '·'} {i+1}. {s}" for i,s in enumerate(x['steps']))+'\n\nLịch sử:\n'+'\n'.join(f"{h['time'][:19]} · Bước {h['step']} · {h['status']}" for h in x['history'][-10:]); self.append(self.schedule_detail,text,True)
    def notify(self,text):
        self.notification.set(now().strftime('%H:%M')+' · '+text); self.chat_line(text,'tool'); self.bell()
    def run_schedule_now(self):
        x=self.selected_schedule()
        if self.proc or not x:return
        if x['state']=='blocked': return messagebox.showwarning('Lịch','Bước bị gián đoạn. Dùng Tiếp tục checkpoint; không tự chạy lại. Nếu checkpoint đã hoàn tất, kiểm tra báo cáo rồi tạo chuỗi mới từ bước còn lại.')
        if x['state'] not in ('queued','held'):return
        if not messagebox.askyesno('Chạy chuỗi','Chạy ngay theo quyền đã lưu?'):return
        x.update(state='queued',due=now().isoformat()); self.store.save(); self.manual_chain=x['id']; self.start_schedule(x)
    def hold_schedule(self):
        x=self.selected_schedule()
        if x and x['state']=='queued':
            if self.manual_chain==x['id']: self.manual_chain=None
            x.update(state='held',message='Đã tạm hoãn'); self.store.save(); self.refresh_schedule()
    def remove_schedule(self):
        x=self.selected_schedule()
        if x and x['state']!='running' and messagebox.askyesno('Xóa lịch','Xóa lịch này? Không xóa workspace hoặc checkpoint.'):
            if self.manual_chain==x['id']: self.manual_chain=None
            self.store.items.remove(x); self.store.save(); self.refresh_schedule()
    def scheduler_tick(self):
        try:
            if not self.proc and not self.grab_current():
                x=next((v for v in self.store.items if v['id']==self.manual_chain and v['state']=='queued'),None) if self.manual_chain else None
                if x is None and self.schedule_enabled.get(): x=self.store.due()
                if x and (x['id']==self.manual_chain or self.schedule_enabled.get()):self.start_schedule(x)
        finally:self.after(2000,self.scheduler_tick)
    def start_schedule(self,x):
        if self.proc:return
        req=x['request']; root=Path(req['root']).resolve()
        try:
            meta=json.loads((self.home/'metadata'/(root.name+'.json')).read_text(encoding='utf-8'))
            if not root.is_dir() or not root.is_relative_to((self.home/'workspaces').resolve()) or meta['root']!=str(root) or meta['meta']!=req['meta']:raise ValueError('Workspace thay đổi hoặc không còn được quản lý')
            self.set_workspace(str(root),req['meta']); self.set_research(req); self.profile.set(req['profile']); self.cpu.set(req['cpu']); self.allow.set(req['allow_commands']); self.auto.set(req['auto_push']); self.rounds.set(str(req['rounds'])); self.calls.set(str(req['max_calls'])); self.test.delete(0,'end'); self.test.insert(0,json.dumps(req['test']) if req.get('test') else ''); self.update_models()
            job=self.home/'jobs'/(now().strftime('%Y%m%d-%H%M%S')+'-'+uuid.uuid4().hex[:6]); self.store.start(x,str(job)); self.schedule_active=x; self.schedule_report={}; task=x['steps'][x['index']]; self.chat_line(f"{x['name']} · Bước {x['index']+1}\n{task}",'user'); self.report_status.set('Đang chạy chuỗi'); self.notify(x['message']); self.refresh_schedule(); self.tabs.select(self.dash)
            params={k:v for k,v in req.items() if k not in ('profile','cpu','root','meta')}
            if not self.launch('run',_job=job,task=task,**params): self.on_worker_exit(False)
        except Exception as e:
            x.update(state='blocked',message=str(e)); self.store.save(); self.schedule_active=None; self.manual_chain=None; self.refresh_schedule(); self.notify(str(e))
    def link_resume(self,job):
        x=next((x for x in self.store.items if x['state']=='blocked' and x.get('job')==str(job)),None)
        if x:self.store.start(x,str(job)); self.schedule_active=x; self.manual_chain=x['id']; self.schedule_report={}; self.refresh_schedule()
    def on_worker_exit(self,ok):
        if self.current_op in ('inventory','setup'):
            self.render_models()
            if not ok:self.model_badge.set('Model: kiểm tra/tải bị lỗi — xem log')
        if self.schedule_active:
            x=self.schedule_active; self.schedule_active=None; self.store.finish(x,self.schedule_report,ok);
            if x['state']!='queued' or x['index']==0: self.manual_chain=None
            self.refresh_schedule(); self.notify(x['name']+' · '+x['message'])
    def read_preferences(self):
        try: p=json.loads(self.prefs.read_text(encoding='utf-8'))
        except (OSError,ValueError):p={}
        self.schedule_enabled.set(bool(p.get('schedule_enabled',False))); self.custom_palette=p.get('custom',{}); self.theme_name.set(p.get('theme','Obsidian Glass')); self.radius=max(10,min(30,int(p.get('radius',22)))) if isinstance(p.get('radius',22),(int,float)) else 22; self.frost=max(0,min(1,float(p.get('frost',.45)))) if isinstance(p.get('frost',.45),(int,float)) else .45;
        try: self.set_palette(self.theme_name.get())
        except (ValueError,TypeError): self.theme_name.set('Graphite'); self.set_palette('Graphite')
    def save_preferences(self):atomic_json(self.prefs,{'theme':self.theme_name.get(),'custom':self.custom_palette,'schedule_enabled':self.schedule_enabled.get(),'radius':self.radius,'frost':self.frost})
    def set_palette(self,name):
        global BG,PANEL,INPUT,BORDER,FG,MUTED,ACCENT,GREEN,SIDE
        palettes={'Graphite':('#181818','#292929','#202020','#3a3a3a','#f2f2f2','#a5a5a5','#8db9ff','#8ad8a9','#151515'),'Midnight':('#101522','#1c2638','#151e2e','#35425c','#eef2ff','#a9b6cf','#a7c5ff','#8ad8c2','#0c111c'),'Lavender':('#1e1928','#30283e','#261f34','#493c59','#f5efff','#c4b5d4','#d5baff','#b0ebcc','#181420'),'Light':('#f8f9fb','#ffffff','#ffffff','#dce0e7','#202634','#566172','#a7c5ff','#167048','#eef0f4'),'Ocean':('#102529','#19363a','#142d32','#365357','#e4f7f7','#a1c4c4','#99e8e1','#8fe0ae','#0c2023')}
        palettes.update({'Obsidian Glass':('#100e20','#1a182c','#242039','#40365e','#f6f3ff','#b8b3cd','#a78bfa','#83e1bb','#141127'),'Graphite Pro':('#18191c','#232428','#303137','#3c3e44','#f5f5f6','#b4b6be','#b9d1ff','#8ad8a9','#141519'),'Pearl Light':('#f1eef6','#fbf9ff','#eeeaf7','#dcd5e9','#292536','#625a73','#7651cf','#166649','#e8e4f0'),'Lavender Frost':('#eee6f6','#faf5fd','#eee2fa','#dccbe9','#352740','#695b77','#7548ca','#1b7255','#e6dbf3'),'Midnight Neon':('#101527','#1b2339','#25314d','#35466b','#edf1ff','#aebcde','#9cbbff','#85ebc0','#0c1120')}); colors=palettes.get(name,palettes['Obsidian Glass'])
        if name=='Custom' and self.custom_palette:
            bg=self.custom_palette.get('bg','#181818'); accent=self.custom_palette.get('accent','#8db9ff'); rgb=tuple(int(bg[i:i+2],16) for i in (1,3,5)); light=sum(rgb)/3>145; fg='#141414' if light else '#f5f5f5'; blend=lambda a,b,t:'#'+''.join(f'{round(x*(1-t)+y*t):02x}' for x,y in zip(a,b)); target=(0,0,0) if light else (255,255,255); colors=(bg,blend(rgb,target,.07),blend(rgb,target,.035),blend(rgb,target,.20),fg,blend(rgb,target,.65),accent,'#14613a' if light else '#9ae3b8',blend(rgb,target,.10))
        BG,PANEL,INPUT,BORDER,FG,MUTED,ACCENT,GREEN,SIDE=colors
    def build_theme_controls(self):
        bar=ttk.Frame(self.settings); bar.pack(fill='x',pady=6); self.label(bar,'Giao diện').pack(side='left',padx=(0,12)); c=ttk.Combobox(bar,textvariable=self.theme_name,values=['Obsidian Glass','Graphite Pro','Pearl Light','Lavender Frost','Midnight Neon','Custom','Graphite','Midnight','Lavender','Light','Ocean'],state='readonly',width=20); c.pack(side='left'); c.bind('<<ComboboxSelected>>',lambda e:self.apply_theme()); self.button(bar,'Màu tùy chọn',self.custom_theme,managed=False)
        row=ttk.Frame(self.settings); row.pack(fill='x',pady=5); self.label(row,'Bo góc').pack(side='left'); radius=tk.IntVar(value=self.radius); frost=tk.DoubleVar(value=self.frost); a=ttk.Scale(row,from_=10,to=30,variable=radius,length=120); a.pack(side='left',padx=8); self.label(row,'Ánh kính').pack(side='left'); b=ttk.Scale(row,from_=0,to=1,variable=frost,length=120); b.pack(side='left',padx=8)
        def update(_=None): self.radius=radius.get(); self.frost=frost.get(); self.apply_theme()
        a.bind('<ButtonRelease-1>',update); b.bind('<ButtonRelease-1>',update)
    def custom_theme(self):
        bg=colorchooser.askcolor(color=BG,parent=self,title='Màu nền')[1]
        if not bg:return
        accent=colorchooser.askcolor(color=ACCENT,parent=self,title='Màu nhấn')[1]
        if not accent:return
        self.custom_palette={'bg':bg,'accent':accent}; self.theme_name.set('Custom'); self.apply_theme()
    def apply_theme(self):
        old=(BG,PANEL,INPUT,BORDER,FG,MUTED,ACCENT,GREEN,SIDE); self.set_palette(self.theme_name.get()); new=(BG,PANEL,INPUT,BORDER,FG,MUTED,ACCENT,GREEN,SIDE); mapping=dict(zip(old,new)); self.style_ui(); self.configure(bg=BG)
        def walk(w):
            if isinstance(w,(tk.Text,tk.Listbox,tk.Label,tk.Toplevel)):
                for key in ('background','foreground','insertbackground','highlightbackground','selectbackground','selectforeground'):
                    try:
                        value=w.cget(key)
                        if value in mapping:w.configure(**{key:mapping[value]})
                    except tk.TclError:pass
            for child in w.winfo_children():walk(child)
        walk(self); self.activity.tag_configure('user',background=INPUT); self.refresh_icons();
        for surface in self.surfaces: surface.recolor(BG,PANEL,BORDER,self.radius,self.frost)
        for surface in self.agent_surfaces: surface.recolor(PANEL,INPUT,BORDER,min(self.radius,14),self.frost)
        self.bubbles=[b for b in self.bubbles if b.winfo_exists()]
        for b in self.bubbles:b.recolor(self.bubble_colors(b.role),self.radius,self.frost)
        for tag in ('user_header','ai_header'):self.activity.tag_configure(tag,foreground=ACCENT)
        self.activity.tag_configure('role',foreground=GREEN); self.activity.tag_configure('tool',foreground=MUTED); self.save_preferences()
    def toggle_advanced(self):
        if self.advanced.winfo_manager(): self.advanced.pack_forget(); self.composer_shell.configure(height=180)
        else: self.advanced.pack(fill='x'); self.composer_shell.configure(height=305)
    def hardware_tick(self):
        try:
            import psutil
            m=psutil.virtual_memory(); self.hardware.set(f'CPU {psutil.cpu_percent():.0f}%   RAM {m.used/2**30:.1f}/{m.total/2**30:.1f} GB')
        except ImportError: self.hardware.set('Giám sát CPU/RAM tùy chọn: pip install psutil')
        self.hardware_quick.set(self.hardware.get()); self.after(2000,self.hardware_tick)
    def update_models(self):
        cfg=read_config(HERE/('config-'+self.profile.get()+'.json'))
        for k,v in cfg['models'].items(): self.model_labels[k].set(v)
        self.modelsummary.set('Context: '+str(cfg['num_ctx'])+' token · 4 model, chạy lần lượt'); self.render_models()
    def append(self,w,s,clear=False):
        w.configure(state='normal');
        if clear: w.delete('1.0','end')
        w.insert('end',s+'\n'); w.see('end'); w.configure(state='disabled')
        if w is getattr(self,'log',None): self.feed_log(s)
    def restore(self):
        try:
            d=json.loads(self.statefile.read_text(encoding='utf-8')); self.set_workspace(d['root'],d['meta'])
        except (OSError,ValueError,KeyError): pass
    def set_workspace(self,root,meta):
        newroot=Path(root).resolve()
        if self.rootpath!=newroot: self.access.set('workspace'); self.allow.set(False); self.auto.set(False); self.update_access_controls(); self.research_enabled.set(False); self.research_packages=[]; self.research_artifacts=[]; self.research_label.set('Research: Tắt')
        self.rootpath=newroot; self.meta=meta; self.project.set(str(self.rootpath)); self.branch.set(meta.get('branch') or 'Local copy'); self.gitinfo.set((meta.get('remote') or 'Không có GitHub remote')+'  |  '+(meta.get('branch') or 'Local folder')); self.statefile.write_text(json.dumps({'root':str(self.rootpath),'meta':meta},ensure_ascii=False),encoding='utf-8'); self.filepath=None; self.editor.delete('1.0','end'); self.refresh_files()
    def open_folder(self):
        p=filedialog.askdirectory();
        if p: self.prepare(p)
    def clone_dialog(self):
        from tkinter.simpledialog import askstring
        p=askstring('Clone GitHub','URL HTTPS repository GitHub:',parent=self)
        if p: self.prepare(p.strip())
    def prepare(self,source):
        if not messagebox.askyesno('Workspace độc lập','Tạo bản sao / clone riêng, không sửa thư mục nguồn. Với Git, nguồn cần sạch. Tiếp tục?'): return
        name=Path(source.rstrip('/')).stem[:50] or 'project'; name=re.sub(r'[^\w.-]','_',name); dest=self.home/'workspaces'/(name+'-'+uuid.uuid4().hex[:8]); self.launch('prepare',source=source,root=str(dest))
    def open_existing(self):
        p=filedialog.askdirectory(initialdir=self.home/'workspaces')
        if not p: return
        try:
            root=Path(p).resolve(); meta=json.loads((self.home/'metadata'/ (root.name+'.json')).read_text(encoding='utf-8')); 
            if not root.is_relative_to((self.home/'workspaces').resolve()) or meta['root']!=str(root): raise ValueError('Not managed workspace')
            self.set_workspace(str(root),meta['meta'])
        except Exception as e: messagebox.showerror('Workspace','Chỉ mở workspace do Studio tạo: '+str(e))
    def refresh_files(self):
        self.tree.delete(*self.tree.get_children()); self.filemap={}
        if not self.rootpath: return
        folders={}
        for i,p in enumerate(files(self.rootpath)):
            if i>=5000: break
            rel=p.relative_to(self.rootpath); parent=''
            for j,part in enumerate(rel.parts[:-1]):
                k='/'.join(rel.parts[:j+1]);
                if k not in folders: folders[k]=self.tree.insert(parent,'end',text=part)
                parent=folders[k]
            node=self.tree.insert(parent,'end',text=rel.name); self.filemap[node]=rel.as_posix()
    def read_file(self,event=None):
        sel=self.tree.selection(); rel=self.filemap.get(sel[0]) if sel else None
        if not rel or self.proc: return
        try:
            p=safe(self.rootpath,rel)
            if p.stat().st_size>1_000_000: raise ValueError('File >1 MB')
            data=p.read_text(encoding='utf-8'); self.editor.delete('1.0','end'); self.editor.insert('1.0',data); self.filepath=rel
        except Exception as e: messagebox.showerror('Code',str(e))
    def save_file(self):
        if self.proc or not self.filepath: return
        try: safe(self.rootpath,self.filepath).write_text(self.editor.get('1.0','end-1c'),encoding='utf-8'); self.status.set('Đã lưu '+self.filepath)
        except Exception as e: messagebox.showerror('Code',str(e))
    def argv(self,text):
        a=json.loads(text)
        if not isinstance(a,list) or not a or any(not isinstance(x,str) or not x for x in a): raise ValueError('Lệnh phải là mảng JSON chuỗi.')
        return a
    def permission_menu(self):
        if self.proc:return
        menu=tk.Menu(self,tearoff=False,bg=PANEL,fg=FG,activebackground=INPUT,activeforeground=FG)
        for key,title in LABELS.items(): menu.add_command(label=title+('  ✓' if key==self.access.get() else ''),command=lambda k=key:self.choose_access(k))
        menu.tk_popup(self.access_button.winfo_rootx(),self.access_button.winfo_rooty()+self.access_button.winfo_height())
    def choose_access(self,key,confirm=True):
        if self.proc:return False
        if key=='full':
            if not self.rootpath:
                if confirm:messagebox.showwarning('Full Access','Mở workspace trước.')
                return False
            if confirm and not messagebox.askyesno('Full Access','Cấp quyền cho workspace '+self.rootpath.name+'?\nAI được chạy lệnh, nghiên cứu, cài gói PyPI và tải dữ liệu không cần danh sách duyệt trước. Terminal KHÔNG sandbox: có thể truy cập file ngoài workspace theo quyền OS. Chỉ dùng dự án tin cậy; tốt nhất trong VM. GitHub auto push là lựa chọn riêng, chỉ khi test đạt.'):return False
        self.access.set(key)
        if key=='readonly':self.allow.set(False);self.auto.set(False);self.research_packages=[];self.research_artifacts=[]
        elif key=='full':self.allow.set(True);self.research_enabled.set(True);self.research_label.set('Research: Sẵn sàng');self.research_packages=[];self.research_artifacts=[]
        else:
            self.allow.set(False);self.auto.set(False);self.research_packages=[];self.research_artifacts=[]
        self.update_access_controls();return True
    def update_access_controls(self):
        key=self.access.get(); self.allow_widget.configure(state='normal' if key=='workspace' and not self.proc else 'disabled'); self.auto_widget.configure(state='normal' if key!='readonly' and not self.proc else 'disabled')
    def research_request(self,enabled=None):
        enabled=self.research_enabled.get() if enabled is None else enabled
        return dict(access_mode=self.access.get(),research=bool(enabled),research_packages=list(self.research_packages) if enabled else [],research_artifacts=list(self.research_artifacts) if enabled else [])
    def set_research(self,req):
        self.access.set(mode(req)); self.research_enabled.set(bool(req.get('research',False))); self.research_packages=list(req.get('research_packages') or []); self.research_artifacts=list(req.get('research_artifacts') or []); self.research_label.set('Research: Sẵn sàng' if self.research_enabled.get() else 'Research: Tắt'); self.update_access_controls()
    def research_dialog(self):
        if self.proc:return
        if self.access.get()=='full':return messagebox.showinfo('Research • Full Access','Research đã bật. Tester được tự chọn phiên bản gói PyPI chính xác và tải dữ liệu HTTPS. Không cần danh sách thủ công. Chuyển sang Workspace nếu muốn giới hạn từng gói/tệp.')
        if self.access.get()=='readonly':
            self.research_enabled.set(not self.research_enabled.get()); self.research_label.set('Research: Sẵn sàng' if self.research_enabled.get() else 'Research: Tắt'); return
        w=tk.Toplevel(self); w.title('Research & Verification'); w.geometry('760x615'); w.transient(self); w.grab_set(); f=ttk.Frame(w,padding=20); f.pack(fill='both',expand=True)
        self.label(f,'Research & Verification',style='Title.TLabel').pack(anchor='w'); self.label(f,'Hai agent bổ sung: tìm nguồn và đối chiếu độc lập. Model vẫn chạy cục bộ.',style='Muted.TLabel',wraplength=690).pack(anchor='w',pady=8)
        on=tk.BooleanVar(value=self.research_enabled.get()); ttk.Checkbutton(f,text='Cho phép truy cập nguồn HTTPS công khai trong nhiệm vụ',variable=on).pack(anchor='w')
        self.label(f,'Danh sách phiên bản Python được phép cài (mỗi dòng name==version)').pack(anchor='w',pady=(16,4)); packages=self.text(f,4); packages.pack(fill='x'); packages.insert('1.0','\n'.join(self.research_packages))
        self.label(f,'Tệp được phép tải: JSON URL, đường dẫn tương đối và SHA-256; tối đa 32 MB/tệp').pack(anchor='w',pady=(16,4)); artifacts=self.text(f,6); artifacts.pack(fill='both',expand=True); artifacts.insert('1.0',json.dumps(self.research_artifacts,ensure_ascii=False,indent=2))
        self.label(f,'Ví dụ: [{"url":"https://example.org/data.csv","path":"data/data.csv","sha256":"...64 ký tự hex..."}]\nĐể trống danh sách nếu chỉ research. Cài/tải cần thêm quyền Terminal. Không tự chạy tệp tải xuống. Truy vấn công khai có thể làm lộ thông tin do AI tạo; không dùng với source nhạy cảm.',style='Muted.TLabel',wraplength=690).pack(anchor='w',pady=8)
        def save():
            try:
                p=[x.strip() for x in packages.get('1.0','end-1c').splitlines() if x.strip()]; a=json.loads(artifacts.get('1.0','end-1c').strip() or '[]'); req=dict(access_mode=self.access.get(),research=on.get(),research_packages=p if on.get() else [],research_artifacts=a if on.get() else [],allow_commands=True); research_permissions(req); self.set_research(req); w.destroy()
            except Exception as e:messagebox.showerror('Research',str(e),parent=w)
        ttk.Button(f,text='Lưu quyền',style='Accent.TButton',command=save).pack(anchor='e')
    def show_sources(self):
        w=tk.Toplevel(self); w.title('Nguồn & kiểm chứng'); w.geometry('900x680'); f=ttk.Frame(w,padding=16); f.pack(fill='both',expand=True)
        self.label(f,'Nguồn & kiểm chứng',style='Title.TLabel').pack(anchor='w'); jobs=sorted((self.home/'jobs').glob('*/checkpoint.json'),reverse=True)[:100]
        selected=tk.StringVar(value=str(jobs[0].parent.name) if jobs else ''); cb=ttk.Combobox(f,textvariable=selected,values=[j.parent.name for j in jobs],state='readonly'); cb.pack(fill='x',pady=8)
        summary=tk.StringVar(value='Chọn phiên có Research'); self.label(f,var=summary,wraplength=820).pack(anchor='w'); rows=ttk.Treeview(f,columns=('kind','url'),show='headings',height=8); rows.heading('kind',text='Loại'); rows.heading('url',text='Nguồn'); rows.column('kind',width=100,stretch=False); rows.pack(fill='x',pady=8); detail=self.text(f,10); detail.pack(fill='both',expand=True); data={}
        def load(*_):
            rows.delete(*rows.get_children()); data.clear(); detail.delete('1.0','end'); job=next((j for j in jobs if j.parent.name==selected.get()),None)
            if not job:return
            try:
                c=json.loads(job.read_text(encoding='utf-8')); data.update(c.get('evidence',{})); summary.set(f"{len(data)} nguồn · Audit: {c.get('audit') or 'chưa hoàn tất'} · Citation: "+', '.join(c.get('audit_citations',[])))
                for i,e in data.items(): rows.insert('','end',iid=i,values=(e.get('kind'),e.get('url')))
            except Exception as e:summary.set(str(e))
        def show(*_):
            sel=rows.selection()
            if sel: detail.delete('1.0','end'); detail.insert('1.0',json.dumps(data[sel[0]],ensure_ascii=False,indent=2))
        def open_url():
            sel=rows.selection()
            if sel:
                url=data[sel[0]].get('url','')
                if url.startswith('https://'):webbrowser.open(url)
        rows.bind('<<TreeviewSelect>>',show); cb.bind('<<ComboboxSelected>>',load); ttk.Button(f,text='Mở nguồn trong trình duyệt',command=open_url).pack(anchor='e',pady=6); load()
    def run_agents(self):
        if self.proc: return
        if not self.rootpath: return messagebox.showwarning('Workspace','Mở dự án trước.')
        try:
            task=self.task.get('1.0','end-1c').strip(); raw=self.test.get().strip() if self.access.get()!='readonly' else ''; test=self.argv(raw) if raw else None; rounds=int(self.rounds.get()); calls=int(self.calls.get())
            if not task or len(task)>6000 or not 1<=rounds<=5 or not 10<=calls<=300: raise ValueError('Kiểm tra yêu cầu, vòng lặp và giới hạn lượt.')
            if test and not self.allow.get(): raise ValueError('Bật quyền terminal để chạy test.')
            research_permissions({'allow_commands':self.allow.get(),**self.research_request()})
            if self.auto.get() and (not test or not self.meta.get('remote') or not self.meta.get('branch')): raise ValueError('Auto push cần GitHub workspace và lệnh test xác minh.')
        except Exception as e: return messagebox.showerror('Cấu hình',str(e))
        warn=('AI chỉ đọc và báo cáo.' if self.access.get()=='readonly' else 'AI sẽ tự sửa file trong workspace.')+ ('\nLệnh chạy với quyền tài khoản OS, không sandbox; có thể truy cập dữ liệu khác và Internet. Chỉ chạy dự án tin cậy, ưu tiên VM.' if self.allow.get() else '')+ ('\nCho phép commit/push nhánh '+self.meta['branch']+' lên '+self.meta['remote']+' khi test đạt.' if self.auto.get() else '')
        if self.access.get()=='full': warn+='\nFull Access: tự chọn gói PyPI và tải dữ liệu HTTPS không cần danh sách.'
        if self.research_enabled.get() and self.access.get()!='full': warn+='\nResearch gửi truy vấn/tải trang HTTPS công khai; không cấp quyền gửi source. Truy vấn do AI tạo vẫn có thể chứa dữ liệu nhạy cảm.\nCài/tải đã cho phép: '+str(len(self.research_packages))+' gói, '+str(len(self.research_artifacts))+' tệp.'
        if not messagebox.askyesno('Cấp quyền',warn): return
        self.chat_line(task,'user')
        for v in self.agent_status.values(): v.set('Chờ')
        self.report_status.set('Đang chạy'); started=self.launch('run',task=task,test=test,rounds=rounds,max_calls=calls,allow_commands=self.allow.get(),auto_push=self.auto.get(),**self.research_request());
        if started:self.task.delete('1.0','end')
    def git_action(self,op):
        if not self.rootpath or not self.meta.get('branch'): return messagebox.showwarning('Git','Cần workspace Git.')
        if op!='review' and not messagebox.askyesno('Xác nhận Git',f'{op.upper()} trên nhánh {self.meta["branch"]}\nRemote: {self.meta.get("remote")}\nTiếp tục?'): return
        self.launch(op,title=self.titleentry.get())
    def chat_dialog(self):
        from tkinter.simpledialog import askstring
        role=askstring('Chọn AI','Nhập architect, coder, debugger hoặc tester:',initialvalue='coder',parent=self)
        if role is None: return
        if role not in dict(ROLES): return messagebox.showerror('Chat','Vai trò không hợp lệ')
        prompt=askstring('Chat local','Câu hỏi (không tự đọc file):',parent=self)
        if prompt: self.tabs.select(self.dash); self.chat_line(prompt,'user'); self.launch('chat',role=role,prompt=prompt)
    def manual_command(self):
        if not self.rootpath: return messagebox.showwarning('Terminal','Mở dự án trước.')
        try: a=self.argv(self.cmd.get())
        except Exception as e: return messagebox.showerror('Terminal',str(e))
        if messagebox.askyesno('Terminal','Chạy với quyền tài khoản OS, không sandbox?\n'+str(a)): self.launch('terminal',argv=a)
    def resume_dialog(self):
        if self.proc: return
        jobs=[]
        for p in sorted((self.home/'jobs').glob('*/checkpoint.json'),reverse=True):
            try:
                c=json.loads(p.read_text(encoding='utf-8')); r=json.loads((p.parent/'request.json').read_text(encoding='utf-8'))
                if c['done'] and not (r.get('auto_push') and c['verdict']=='done' and c.get('test') and c['test']['exit_code']==0 and c['sync'] in (None,'pending')): continue
                if not Path(r['root']).is_dir(): continue
                jobs.append((p.parent,c,r))
            except (OSError,ValueError,KeyError): continue
        if not jobs: return messagebox.showinfo('Checkpoint','Không có nhiệm vụ chưa hoàn tất có checkpoint V3.1.')
        w=tk.Toplevel(self); w.title('Tiếp tục checkpoint'); w.geometry('850x430'); w.transient(self); w.configure(bg=BG)
        self.label(w,'Chọn nhiệm vụ đã lưu — giữ nguyên workspace, cấu hình và quyền gốc.').pack(anchor='w',padx=12,pady=10)
        tree=ttk.Treeview(w,columns=('job','stage','task'),show='headings',selectmode='browse'); tree.pack(fill='both',expand=True,padx=12)
        for col,label,width in [('job','Phiên / workspace',250),('stage','Vị trí checkpoint',170),('task','Nhiệm vụ',380)]: tree.heading(col,text=label); tree.column(col,width=width)
        for i,(job,c,r) in enumerate(jobs): tree.insert('','end',iid=str(i),values=(job.name+' / '+Path(r['root']).name, f"{c['phase']} · R{c['round']} · S{c['step']+1} · A{c['action_index']}",r['task'][:100]))
        tree.selection_set('0')
        def go():
            sel=tree.selection()
            if not sel:return
            job,c,r=jobs[int(sel[0])]; pending=c.get('pending'); retry=False
            if pending and pending['kind']=='command':
                retry=messagebox.askyesno('Lệnh bị gián đoạn','Không thể biết lệnh đã thực hiện tác dụng phụ chưa. Kiểm tra workspace và tiến trình trước. Chấp nhận trạng thái file hiện tại và CHẠY LẠI lệnh này?\n'+str(pending['argv']),parent=w)
                if not retry:return
            if c.get('sync')=='pending':
                messagebox.showwarning('Git','Đồng bộ Git trước đó bị gián đoạn. Kiểm tra GitHub thủ công; hệ thống sẽ không tự push lại.',parent=w)
            if not messagebox.askyesno('Tiếp tục','Khôi phục nhiệm vụ và quyền ban đầu?\n'+r['root']+'\nTerminal: '+str(r.get('allow_commands'))+' | Auto push: '+str(r.get('auto_push'))+' | Research: '+str(r.get('research',False)),parent=w):return
            w.destroy(); self.set_workspace(r['root'],r['meta']); self.set_research(r); self.profile.set(r['profile']); self.cpu.set(r.get('cpu',False)); self.allow.set(r.get('allow_commands',False)); self.auto.set(r.get('auto_push',False)); self.rounds.set(str(r['rounds'])); self.calls.set(str(r.get('max_calls',80))); self.update_models(); self.task.delete('1.0','end'); self.task.insert('1.0',r['task']); self.test.delete(0,'end'); self.test.insert(0,json.dumps(r['test'],ensure_ascii=False) if r.get('test') else '')
            self.report_status.set('Tiếp tục checkpoint'); self.tabs.select(self.dash); self.link_resume(job); started=self.launch('run',resume_job=job,retry_command=retry);
            if not started: self.on_worker_exit(False)
        ttk.Button(w,text='Tiếp tục đã chọn',command=go,style='Accent.TButton').pack(pady=10); w.grab_set()
    def launch(self,op,resume_job=None,**kwargs):
        if self.proc: return
        if resume_job:
            job=Path(resume_job); path=job/'request.json'; req=json.loads(path.read_text(encoding='utf-8')); req['retry_command']=bool(kwargs.get('retry_command')); path=job/'resume-request.json'; path.write_text(json.dumps(req,ensure_ascii=False),encoding='utf-8'); (job/'pause.request').unlink(missing_ok=True)
        else:
            job=Path(kwargs.pop('_job',None) or (self.home/'jobs'/(datetime.datetime.now().strftime('%Y%m%d-%H%M%S')+'-'+uuid.uuid4().hex[:6]))); job.mkdir(parents=True,exist_ok=True)
            req={'op':op,'home':str(job),'root':str(self.rootpath or ''),'meta':self.meta,'profile':self.profile.get(),'cpu':self.cpu.get(),**kwargs}; path=job/'request.json'; path.write_text(json.dumps(req,ensure_ascii=False),encoding='utf-8')
        self.current_job=job
        flags={'creationflags':subprocess.CREATE_NEW_PROCESS_GROUP|subprocess.CREATE_NO_WINDOW} if os.name=='nt' else {'start_new_session':True}; env=os.environ.copy(); env['PYTHONIOENCODING']='utf-8'; env['PYTHONUNBUFFERED']='1'
        try: self.proc=subprocess.Popen(worker_command(path),stdout=subprocess.PIPE,stderr=subprocess.STDOUT,encoding='utf-8',errors='replace',env=env,**flags)
        except Exception as e: messagebox.showerror('Worker',str(e)); return False
        self.current_op=op; self.chat_role='AI Dev Studio'; self.log_output_mode=False; self.finished=False; self.schedule_report={}; self.stop_requested=False; self.status.set('Đang chạy: '+op); self.append(self.log,'\n── '+op+' ──'); self.stopbutton.configure(state='normal',text='Ⅱ  Tạm dừng' if op=='run' else '■  Dừng')
        for b in self.buttons: b.configure(state='disabled')
        self.update_access_controls(); self.editor.configure(state='disabled'); proc=self.proc
        def reader():
            with (job/'transcript.txt').open('a',encoding='utf-8') as transcript:
                for line in proc.stdout:
                    if not line.startswith('@STUDIO@'): transcript.write(line); transcript.flush()
                    self.events.put(('line',line.rstrip('\r\n')))
            self.events.put(('exit',proc.wait()))
        threading.Thread(target=reader,daemon=True).start(); return True
    def drain(self):
        for _ in range(200):
            try: typ,value=self.events.get_nowait()
            except queue.Empty: break
            if typ=='device':
                self.device_busy=False; self.show_device(value); continue
            if typ=='auth':
                self.auth_busy=False; self.github_label.set(value['label']); continue
            if typ=='exit':
                ok=self.finished and value==0 and not self.stop_requested; self.proc=None; self.stopbutton.configure(state='disabled'); self.editor.configure(state='normal'); self.filepath=None; self.editor.delete('1.0','end')
                for b in self.buttons: b.configure(state='readonly' if isinstance(b,ttk.Combobox) else 'normal')
                self.update_access_controls(); self.status.set('Hoàn tất thao tác' if ok else 'Đã dừng / lỗi — xem log');
                if self.current_op=='run' and not ok: self.report_status.set('Đã dừng / lỗi — kiểm tra checkpoint');
                self.on_worker_exit(ok); self.refresh_files(); self.load_reports(); self.refresh_recent(); continue
            if value.startswith('@STUDIO@'):
                try: self.handle(json.loads(value[8:])); continue
                except Exception as e: self.append(self.log,'Event error: '+str(e))
            self.append(self.log,value)
            m=re.fullmatch(r'=== (ARCHITECT|CODER|DEBUGGER|TESTER|VERIFIER|RESEARCHER|AUDITOR) ===',value)
            if m:
                key=m[1].lower();
                if key in ('researcher','auditor'): self.research_label.set('Research: '+('Đang tìm nguồn' if key=='researcher' else 'Đang đối chiếu'))
                key={'verifier':'architect','researcher':'architect','auditor':'debugger'}.get(key,key)
                for k,v in self.agent_status.items():
                    if v.get()=='Đang xử lý': v.set('Đã qua giai đoạn')
                    if k==key: v.set('Đang xử lý')
        self.after(100,self.drain)
    def handle(self,e):
        k=e['kind']
        if k=='workspace':
            root=Path(e['root']); meta_dir=self.home/'metadata'; meta_dir.mkdir(exist_ok=True); (meta_dir/(root.name+'.json')).write_text(json.dumps({'root':str(root),'meta':e['meta']}),encoding='utf-8'); self.editor.configure(state='normal'); self.set_workspace(str(root),e['meta']); self.editor.configure(state='disabled')
        elif k=='chat_summary':
            self.chat_role={'architect':'Kiến trúc sư','coder':'Lập trình viên','debugger':'Debugger','tester':'Build & Test','researcher':'Research Agent','auditor':'Evidence Auditor','verifier':'Final Verifier'}.get(e.get('role'),'AI Dev Studio'); self.chat_line(str(e.get('text',''))[:12000],'answer')
        elif k=='git_result': self.append(self.gitout,e['output'],True)
        elif k=='report':
            r=e['report']; rr=r.get('research',{}); self.research_label.set('Research: '+str(len(rr.get('sources',[])))+' nguồn · '+str(rr.get('audit') or 'chưa kiểm định') if rr.get('enabled') else 'Research: Tắt'); self.schedule_report=r; changes=r.get('changes',{}); self.changed.set('Thay đổi: '+ ' · '.join(f'{len(changes.get(key,[]))} {label}' for key,label in [('added','mới'),('modified','sửa'),('deleted','xóa')])); self.chat_line('Kết quả: '+r['status']+' · '+self.changed.get(),'role'); self.report_status.set({'verified':'Test đạt + AI review','reviewed_unverified':'Review xong / chưa test','incomplete':'Chưa hoàn tất','paused':'Đã lưu checkpoint / tạm dừng'}[r['status']]); self.append(self.report,json.dumps(r,ensure_ascii=False,indent=2),True)
            for v in self.agent_status.values():
                if v.get()=='Đang xử lý': v.set('Đã qua giai đoạn')
        elif k=='model_inventory':
            self.model_cache.update(e['models']); self.render_models()
        elif k=='model_download': self.download_event(e)
        elif k=='models_ready': self.status.set('Model local sẵn sàng: '+e['profile'])
        elif k=='finished': self.finished=e['ok']
    def load_reports(self):
        paths=sorted((self.home/'jobs').glob('*/report.json'),reverse=True)[:25]; out=[]
        for p in paths:
            try: out.append(str(p)+'\n'+p.read_text(encoding='utf-8'))
            except OSError: pass
        if out: self.append(self.report,'\n\n'.join(out),True)
    def open_data(self):
        if os.name=='nt': os.startfile(self.home)
        else: subprocess.Popen(['xdg-open',str(self.home)])
    def stop(self):
        if not self.proc: return
        if self.current_op=='run' and self.current_job and not (self.current_job/'pause.request').exists():
            (self.current_job/'pause.request').touch(); self.status.set('Đang tạm dừng tại ranh giới thao tác...'); self.stopbutton.configure(text='■  Buộc dừng'); return
        if self.current_op=='run' and not messagebox.askyesno('Buộc dừng','Thao tác đang chạy có thể chưa hoàn tất. Buộc dừng?'): return
        self.force_stop()
    def force_stop(self):
        if not self.proc: return
        self.stop_requested=True; self.status.set('Đang dừng worker...'); p=self.proc
        try:
            if os.name=='nt': subprocess.Popen(['taskkill','/PID',str(p.pid),'/T','/F'],creationflags=subprocess.CREATE_NO_WINDOW,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
            else: os.killpg(p.pid,signal.SIGKILL)
        except OSError: p.kill()
    def close(self):
        if self.proc:
            if not messagebox.askyesno('Thoát','Dừng tác vụ đang chạy và thoát?'): return
            self.force_stop()
        self.destroy()
if __name__=='__main__':
    # In windowed builds, stdout/stderr may be None. Persist startup failures.
    try:
        if len(sys.argv)==3 and sys.argv[1]=='--smoke-test':
            import tempfile
            with tempfile.TemporaryDirectory() as td:
                HOME=Path(td)/'data'; app=Studio(); app.update();
                for page in (app.automation,app.settings,app.gitpage,app.code,app.term,app.history,app.devicepage,app.dash): app.tabs.select(page); app.update_idletasks()
                app.theme_name.set('Light'); app.apply_theme(); app.theme_name.set('Graphite'); app.apply_theme(); app.toggle_inspector(); app.toggle_inspector(); app.new_chat(); app.update_idletasks(); app.destroy()
            Path(sys.argv[2]).write_text('OK',encoding='utf-8')
        else:
            HOME.mkdir(parents=True,exist_ok=True)
            with workspace_lock(HOME/'studio-instance.lock'): Studio().mainloop()
    except Exception:
        import traceback
        HOME.mkdir(parents=True,exist_ok=True)
        (HOME/'startup-error.log').write_text(traceback.format_exc(),encoding='utf-8')
        try: messagebox.showerror('Dev Studio', 'Startup error: '+str(HOME/'startup-error.log'))
        except Exception: pass
        raise

