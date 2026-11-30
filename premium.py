"""Presentation helpers: anti-aliased rounded surfaces and vector icons.
Frost is a rendered soft tint, not a live desktop transparency effect.
"""
import tkinter as tk
from tkinter import ttk
from PIL import Image, ImageDraw, ImageFilter, ImageTk

def rgb(c): return tuple(int(c[i:i+2],16) for i in (1,3,5))
def mix(a,b,t): return '#'+''.join(f'{round(x*(1-t)+y*t):02x}' for x,y in zip(rgb(a),rgb(b)))

def rounded_image(w,h,bg,fill,border,radius=20,frost=.25,shadow=True):
    scale=2; W,H=w*scale,h*scale; pad=5*scale if shadow else 0; r=max(0,min(radius*scale,(min(W,H)-2*pad)//2))
    im=Image.new('RGB',(W,H),bg); rect=(pad,pad,W-pad-1,H-pad-1)
    if W<=2*pad or H<=2*pad: return im.resize((w,h))
    if shadow:
        layer=Image.new('RGBA',(W,H)); d=ImageDraw.Draw(layer); d.rounded_rectangle((pad,pad+2*scale,W-pad-1,H-pad+scale-1),r,fill=(0,0,0,100)); im=Image.alpha_composite(im.convert('RGBA'),layer.filter(ImageFilter.GaussianBlur(4*scale))).convert('RGB')
    d=ImageDraw.Draw(im); d.rounded_rectangle(rect,r,fill=fill,outline=border,width=scale)
    if frost:
        d.line((pad+r,pad+scale,W-pad-r,pad+scale),fill=mix(fill,'#ffffff',min(.25,frost*.22)),width=scale)
    return im.resize((w,h),Image.Resampling.LANCZOS)

class Surface(tk.Canvas):
    def __init__(self,parent,background,fill,border,radius=20,frost=.35,width=1,height=1):
        super().__init__(parent,bg=background,width=width,height=height,highlightthickness=0,bd=0)
        self.colors=(background,fill,border); self.radius=radius; self.frost=frost; self.inset=14; self.pending=None; self.photo=None
        self.bgitem=self.create_image(0,0,anchor='nw'); self.content=ttk.Frame(self,style='Panel.TFrame',padding=0); self.win=self.create_window(14,14,window=self.content,anchor='nw')
        self.bind('<Configure>',self.resize); self.content.bind('<Configure>',self.fit)
    def fit(self,event=None):
        if not self.winfo_ismapped(): return
    def resize(self,event=None):
        if self.pending is not None: self.after_cancel(self.pending)
        self.pending=self.after_idle(self.paint)
    def paint(self):
        self.pending=None; w,h=self.winfo_width(),self.winfo_height()
        if w<30 or h<30:return
        self.photo=ImageTk.PhotoImage(rounded_image(w,h,*self.colors,self.radius,self.frost),master=self); self.itemconfigure(self.bgitem,image=self.photo); self.coords(self.win,self.inset,self.inset); self.itemconfigure(self.win,width=max(1,w-2*self.inset),height=max(1,h-2*self.inset))
    def recolor(self,background,fill,border,radius,frost):
        self.colors=(background,fill,border); self.radius=radius; self.frost=frost; self.configure(bg=background); self.resize()

def icon(name,color,size=20):
    s=3; im=Image.new('RGBA',(size*s,size*s)); d=ImageDraw.Draw(im); col=rgb(color)+(255,); k=size*s/24; p=lambda xy:tuple(round(v*k) for v in xy); lw=max(2,round(1.65*k))
    def line(*xy):d.line([p(a) for a in xy],fill=col,width=lw,joint='curve')
    def rect(x,y,w,h,r=2):d.rounded_rectangle(p((x,y,x+w,y+h)),round(r*k),outline=col,width=lw)
    def circle(x,y,r):d.ellipse(p((x-r,y-r,x+r,y+r)),outline=col,width=lw)
    if name=='chat': rect(3,4,18,13,4); line((7,17),(7,21),(12,17)); line((7,9),(17,9)); line((7,13),(13,13))
    elif name=='clock':circle(12,12,9);line((12,6),(12,12),(16,14))
    elif name=='code':line((8,6),(3,12),(8,18));line((16,6),(21,12),(16,18));line((14,4),(10,20))
    elif name=='git':circle(6,5,2.5);circle(6,19,2.5);circle(18,7,2.5);line((6,8),(6,16));line((18,10),(18,12),(15,15),(6,15))
    elif name=='terminal':rect(3,4,18,16);line((6,8),(10,12),(6,16));line((12,16),(17,16))
    elif name=='history':circle(12,12,9);line((12,7),(12,12),(16,12));line((3,4),(3,9),(8,9))
    elif name=='device':rect(3,3,18,13);line((12,16),(12,21));line((7,21),(17,21));line((8,7),(16,7))
    elif name=='settings':circle(12,12,4);circle(12,12,8);line((12,2),(12,4));line((12,20),(12,22));line((2,12),(4,12));line((20,12),(22,12))
    elif name=='folder':line((3,19),(3,5),(10,5),(12,8),(21,8),(21,19),(3,19))
    elif name=='plus':line((12,4),(12,20));line((4,12),(20,12))
    elif name=='globe':circle(12,12,9);d.ellipse(p((8,3,16,21)),outline=col,width=lw);line((3,12),(21,12))
    elif name=='shield':line((12,3),(20,6),(20,12),(17,17),(12,21),(7,17),(4,12),(4,6),(12,3));line((8,12),(11,15),(16,9))
    elif name=='send':line((3,3),(21,12),(3,21),(7,12),(3,3));line((7,12),(21,12))
    elif name=='user':circle(12,8,4);d.arc(p((4,12,20,26)),180,360,fill=col,width=lw)
    elif name=='spark':line((12,2),(14,9),(22,12),(14,15),(12,22),(9,15),(2,12),(9,9),(12,2))
    elif name=='layers':line((12,3),(21,8),(12,13),(3,8),(12,3));line((3,12),(12,17),(21,12));line((3,16),(12,21),(21,16))
    elif name=='panel':rect(3,4,18,16,2);line((15,4),(15,20))
    elif name=='bell':line((4,18),(6,15),(6,9),(8,5),(12,3),(16,5),(18,9),(18,15),(20,18),(4,18));line((10,21),(14,21))
    else:rect(4,4,16,16,4);circle(12,12,3)
    return ImageTk.PhotoImage(im.resize((size,size),Image.Resampling.LANCZOS))

def contrast_text(bg):
    channels=[v/255 for v in rgb(bg)]
    l=sum(a*(v/12.92 if v<=.04045 else ((v+.055)/1.055)**2.4) for a,v in zip((.2126,.7152,.0722),channels))
    return '#161322' if l>.179 else '#ffffff'

class Bubble(tk.Canvas):
    """Rounded message card with selectable-via-copy content and a gradient for user requests."""
    def __init__(self,parent,message,colors,radius,frost,role='user'):
        super().__init__(parent,highlightthickness=0,bd=0,bg=colors[0]); self.message=message; self.role=role; self.photo=None; self.image_item=self.create_image(0,0,anchor='nw'); self.text_item=self.create_text(16,13,text=message,anchor='nw',font=('Segoe UI',11),fill=colors[3]); self.tag_raise(self.text_item); self.bind('<Button-3>',self.menu); self.bind('<Double-Button-1>',self.copy); self.recolor(colors,radius,frost)
    def copy(self,event=None):self.clipboard_clear(); self.clipboard_append(self.message)
    def menu(self,event):
        m=tk.Menu(self,tearoff=False); m.add_command(label='Sao chép nội dung',command=self.copy); m.tk_popup(event.x_root,event.y_root)
    def recolor(self,colors,radius,frost):
        self.colors=colors; self.radius=radius; self.frost=frost; self.configure(bg=colors[0]); self.itemconfigure(self.text_item,fill=colors[3]); self.resize()
    def resize(self):
        available=max(130,self.master.winfo_width()-85); width=max(120,min(760,int(available*(.76 if self.role=='user' else .95)))); self.itemconfigure(self.text_item,width=width-35); x,y,r,b=self.bbox(self.text_item); w=min(width,max(112,r-x+35)); h=max(45,b-y+29); self.configure(width=w,height=h)
        bg,fill,border,fg=self.colors; im=rounded_image(w,h,bg,fill,border,self.radius,self.frost,False)
        if self.role=='user' and self.frost and w>8 and h>8:
            # Soft tone-on-tone gradient clipped to the card, preserving text contrast.
            overlay=Image.new('RGB',(w,h)); d=ImageDraw.Draw(overlay)
            for y in range(h):d.line((0,y,w,y),fill=mix(fill,('#000000' if fg=='#ffffff' else '#ffffff'),.09*y/max(1,h-1)))
            mask=Image.new('L',(w,h)); ImageDraw.Draw(mask).rounded_rectangle((2,2,w-3,h-3),radius=max(1,min(self.radius-2,(h-5)//2)),fill=255); im.paste(overlay,(0,0),mask)
        self.photo=ImageTk.PhotoImage(im,master=self); self.itemconfigure(self.image_item,image=self.photo)
