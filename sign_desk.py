import os, sys, json, hashlib, secrets, re, datetime, tkinter as tk
from tkinter import ttk, filedialog, messagebox, simpledialog
from pathlib import Path
import fitz
from PIL import Image, ImageTk

APP_DIR = Path(os.getenv("APPDATA", str(Path.home()))) / "SignDesk"
APP_DIR.mkdir(parents=True, exist_ok=True)
AUTH_FILE = APP_DIR / "auth.json"
PROFILE_FILE = APP_DIR / "placement.json"

def hash_password(password, salt=None):
    salt = salt or secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), bytes.fromhex(salt), 310000).hex()
    return salt, digest

def verify_password(password):
    if not AUTH_FILE.exists():
        return False
    data = json.loads(AUTH_FILE.read_text(encoding="utf-8"))
    _, digest = hash_password(password, data["salt"])
    return secrets.compare_digest(digest, data["hash"])

def set_password(password):
    salt, digest = hash_password(password)
    AUTH_FILE.write_text(json.dumps({"salt": salt, "hash": digest}), encoding="utf-8")

class SignDesk:
    def __init__(self, root):
        self.root = root
        self.root.title("SignDesk v1.2 | Batch PDF Signing")
        self.root.geometry("1120x760")
        self.root.minsize(940, 650)
        self.files = []
        self.signature_path = None
        self.signature = None
        self.preview_doc = None
        self.preview_page = 0
        self.page_image = None
        self.tk_page = None
        self.drag_start = None
        self.placement = None
        self.placement_locked = False
        self.scale = 1.0
        self.page_origin = (0, 0)
        self.output_dir = ""
        self.filename_text_var = None
        self.filename_preview = None
        self._style()
        if not AUTH_FILE.exists():
            self.first_run()
        else:
            self.login()
        self.build_ui()

    def _style(self):
        s = ttk.Style()
        try: s.theme_use("clam")
        except Exception: pass
        s.configure("TFrame", background="#f4f6fa")
        s.configure("Panel.TFrame", background="white")
        s.configure("TLabel", background="#f4f6fa", foreground="#182230", font=("Segoe UI", 10))
        s.configure("Title.TLabel", font=("Segoe UI Semibold", 20), background="#f4f6fa", foreground="#172b4d")
        s.configure("Sub.TLabel", font=("Segoe UI", 10), foreground="#667085", background="#f4f6fa")
        s.configure("TButton", font=("Segoe UI", 10), padding=8)
        s.configure("Accent.TButton", font=("Segoe UI Semibold", 10), padding=9)
        s.configure("Panel.TLabel", background="white")

    def first_run(self):
        while True:
            p = simpledialog.askstring("Create app password", "Create a password to protect SignDesk:", show="*")
            if p is None: raise SystemExit
            if len(p) < 8:
                messagebox.showwarning("Password too short", "Use at least 8 characters.")
                continue
            q = simpledialog.askstring("Confirm password", "Enter the password again:", show="*")
            if p == q:
                set_password(p); return
            messagebox.showerror("Doesn't match", "The passwords do not match.")

    def login(self):
        for _ in range(5):
            p = simpledialog.askstring("SignDesk locked", "Enter your app password:", show="*")
            if p is None: raise SystemExit
            if verify_password(p): return
            messagebox.showerror("Incorrect password", "That password is not correct.")
        raise SystemExit

    def build_ui(self):
        self.main = ttk.Frame(self.root, padding=18)
        self.main.pack(fill="both", expand=True)
        top = ttk.Frame(self.main); top.pack(fill="x", pady=(0, 14))
        ttk.Label(top, text="SignDesk", style="Title.TLabel").pack(side="left")
        ttk.Label(top, text="Batch PDF signing workspace", style="Sub.TLabel").pack(side="left", padx=14, pady=(9,0))
        ttk.Button(top, text="Change password", command=self.change_password).pack(side="right", padx=5)
        ttk.Button(top, text="Lock app", command=self.lock_app).pack(side="right", padx=5)

        body = ttk.Frame(self.main); body.pack(fill="both", expand=True)
        left = ttk.Frame(body, style="Panel.TFrame", padding=15); left.pack(side="left", fill="y", padx=(0,12))
        right = ttk.Frame(body, style="Panel.TFrame", padding=12); right.pack(side="left", fill="both", expand=True)
        ttk.Label(left, text="1. DOCUMENTS", style="Panel.TLabel", font=("Segoe UI Semibold", 10)).pack(anchor="w")
        ttk.Button(left, text="＋ Add PDF documents", command=self.add_files).pack(fill="x", pady=(10,6))
        ttk.Button(left, text="Remove selected", command=self.remove_file).pack(fill="x")
        self.file_list = tk.Listbox(left, width=34, height=13, relief="flat", bg="#f4f6fa", selectbackground="#d8e7ff", activestyle="none")
        self.file_list.pack(fill="both", expand=True, pady=10)
        self.count_label = ttk.Label(left, text="No documents added", style="Panel.TLabel")
        self.count_label.pack(anchor="w")

        ttk.Separator(left).pack(fill="x", pady=14)
        ttk.Label(left, text="2. SIGNATURE", style="Panel.TLabel", font=("Segoe UI Semibold", 10)).pack(anchor="w")
        ttk.Button(left, text="Choose signature PNG", command=self.choose_signature).pack(fill="x", pady=8)
        self.sig_label = ttk.Label(left, text="No signature selected", style="Panel.TLabel", wraplength=240)
        self.sig_label.pack(anchor="w")
        ttk.Label(left, text="Use only a signature you are authorised to apply.", style="Panel.TLabel", wraplength=245, foreground="#667085").pack(anchor="w", pady=(6,0))
        ttk.Separator(left).pack(fill="x", pady=14)
        ttk.Label(left, text="3. OUTPUT", style="Panel.TLabel", font=("Segoe UI Semibold", 10)).pack(anchor="w")
        ttk.Button(left, text="Choose output folder", command=self.choose_output).pack(fill="x", pady=8)
        self.out_label = ttk.Label(left, text="Output folder: not selected", style="Panel.TLabel", wraplength=245)
        self.out_label.pack(anchor="w")
        ttk.Separator(left).pack(fill="x", pady=12)
        ttk.Label(left, text="4. OUTPUT FILENAME", style="Panel.TLabel", font=("Segoe UI Semibold", 10)).pack(anchor="w")
        ttk.Label(left, text="Optional text inserted before date/time (e.g. psd):", style="Panel.TLabel", wraplength=245).pack(anchor="w", pady=(7,3))
        self.filename_text_var = tk.StringVar(value="")
        name_entry = ttk.Entry(left, textvariable=self.filename_text_var)
        name_entry.pack(fill="x")
        name_entry.bind("<KeyRelease>", lambda _e: self.update_filename_preview())
        ttk.Label(left, text="Date: DDMMYY   |   Time: HHMM (24-hour)", style="Panel.TLabel", foreground="#667085", wraplength=245).pack(anchor="w", pady=(5,3))
        self.filename_preview = ttk.Label(left, text="Example: Document-psd-221226-1122.pdf", style="Panel.TLabel", wraplength=245, foreground="#175cd3")
        self.filename_preview.pack(anchor="w")

        ttk.Label(right, text="PLACEMENT PREVIEW", style="Panel.TLabel", font=("Segoe UI Semibold", 10)).pack(anchor="w")
        ttk.Label(right, text="Drag the signature or enter X/Y coordinates and size. The current date and time will print below it.", style="Panel.TLabel", foreground="#667085").pack(anchor="w", pady=(4,8))
        controls = ttk.Frame(right, style="Panel.TFrame"); controls.pack(fill="x", pady=(0,8))
        ttk.Label(controls, text="Signature size", style="Panel.TLabel").pack(side="left")
        self.size_var = tk.IntVar(value=22)
        self.size_slider = ttk.Scale(controls, from_=5, to=60, variable=self.size_var, command=self.on_size_change, length=150)
        self.size_slider.pack(side="left", padx=7)
        self.size_text = ttk.Label(controls, text="22% width", style="Panel.TLabel"); self.size_text.pack(side="left", padx=(0,12))
        ttk.Label(controls, text="X from left %", style="Panel.TLabel").pack(side="left")
        self.x_var = tk.DoubleVar(value=50.0)
        self.x_spin = ttk.Spinbox(controls, from_=0, to=100, increment=0.5, width=6, textvariable=self.x_var, command=self.on_coordinate_change)
        self.x_spin.pack(side="left", padx=(4,8))
        ttk.Label(controls, text="Y from top %", style="Panel.TLabel").pack(side="left")
        self.y_var = tk.DoubleVar(value=50.0)
        self.y_spin = ttk.Spinbox(controls, from_=0, to=100, increment=0.5, width=6, textvariable=self.y_var, command=self.on_coordinate_change)
        self.y_spin.pack(side="left", padx=4)
        self.x_var.trace_add("write", lambda *_: self.on_coordinate_change())
        self.y_var.trace_add("write", lambda *_: self.on_coordinate_change())
        self.canvas = tk.Canvas(right, bg="#e8edf4", highlightthickness=0)
        self.canvas.pack(fill="both", expand=True)
        self.canvas.bind("<Button-1>", self.start_drag)
        self.canvas.bind("<B1-Motion>", self.drag)
        self.canvas.bind("<ButtonRelease-1>", self.end_drag)
        bottom = ttk.Frame(right, style="Panel.TFrame"); bottom.pack(fill="x", pady=(10,0))
        self.status = ttk.Label(bottom, text="Add PDFs and a signature to begin.", style="Panel.TLabel")
        self.status.pack(side="left", fill="x", expand=True)
        self.confirm_btn = ttk.Button(bottom, text="Confirm & lock placement", command=self.confirm_placement)
        self.confirm_btn.pack(side="right")
        self.batch_btn = ttk.Button(bottom, text="Sign all PDFs", command=self.sign_batch)
        self.batch_btn.pack(side="right", padx=8)
        self.refresh_files()

    def add_files(self):
        paths = filedialog.askopenfilenames(title="Choose PDF documents", filetypes=[("PDF files","*.pdf")])
        for p in paths:
            if p not in self.files: self.files.append(p)
        self.refresh_files()
        if self.files: self.show_preview(self.files[0])

    def remove_file(self):
        sel = self.file_list.curselection()
        if not sel: return
        del self.files[sel[0]]
        self.placement = None; self.placement_locked = False
        self.confirm_btn.config(state="normal") if hasattr(self, "confirm_btn") else None
        self.size_slider.config(state="normal") if hasattr(self, "size_slider") else None
        self.x_spin.config(state="normal") if hasattr(self, "x_spin") else None
        self.y_spin.config(state="normal") if hasattr(self, "y_spin") else None
        self.refresh_files()
        if self.files: self.show_preview(self.files[0])
        else: self.canvas.delete("all")

    def refresh_files(self):
        self.file_list.delete(0, "end")
        for p in self.files: self.file_list.insert("end", Path(p).name)
        self.count_label.config(text=f"{len(self.files)} PDF document(s)")
        self.update_filename_preview()

    def choose_signature(self):
        p = filedialog.askopenfilename(title="Choose transparent signature PNG", filetypes=[("PNG image","*.png")])
        if not p: return
        try:
            im = Image.open(p).convert("RGBA")
            if im.getbbox() is None: raise ValueError("The image is empty.")
            self.signature_path, self.signature = p, im
            self.sig_label.config(text=Path(p).name)
            self.placement = None; self.placement_locked = False
            self.confirm_btn.config(state="normal") if hasattr(self, "confirm_btn") else None
            self.size_slider.config(state="normal") if hasattr(self, "size_slider") else None
            self.x_spin.config(state="normal") if hasattr(self, "x_spin") else None
            self.y_spin.config(state="normal") if hasattr(self, "y_spin") else None
            if self.files: self.show_preview(self.files[0])
        except Exception as e: messagebox.showerror("Signature error", str(e))

    def choose_output(self):
        p = filedialog.askdirectory(title="Choose output folder")
        if p:
            self.output_dir = p
            self.out_label.config(text=f"Output: {p}")

    def show_preview(self, path):
        try:
            if self.preview_doc: self.preview_doc.close()
            self.preview_doc = fitz.open(path); self.preview_page = 0
            self.render_page()
        except Exception as e: messagebox.showerror("Cannot preview PDF", str(e))

    def render_page(self):
        if not self.preview_doc: return
        page = self.preview_doc[self.preview_page]
        pix = page.get_pixmap(matrix=fitz.Matrix(1.25,1.25), alpha=False)
        im = Image.frombytes("RGB", [pix.width,pix.height], pix.samples)
        maxw = max(400, self.canvas.winfo_width()-30); maxh = max(400, self.canvas.winfo_height()-25)
        im.thumbnail((maxw,maxh))
        self.page_image = im
        self.tk_page = ImageTk.PhotoImage(im)
        self.canvas.delete("all")
        x = (self.canvas.winfo_width()-im.width)//2; y = (self.canvas.winfo_height()-im.height)//2
        self.page_origin = (x,y)
        self.canvas.create_image(x,y,anchor="nw",image=self.tk_page,tags="page")
        if self.placement:
            self.draw_signature_overlay()

    def on_size_change(self, *_):
        self.size_text.config(text=f"{int(float(self.size_var.get()))}% width")
        if self.placement:
            self.placement["width_percent"] = float(self.size_var.get())
        if self.page_image: self.render_page()

    def redraw_preview(self, *_):
        self.on_size_change()

    def on_coordinate_change(self, *_):
        if self.placement_locked:
            return
        try:
            x = max(0.0, min(100.0, float(self.x_var.get())))
            y = max(0.0, min(100.0, float(self.y_var.get())))
        except (ValueError, tk.TclError):
            return
        self.placement = {"x": x / 100.0, "y": y / 100.0, "width_percent": float(self.size_var.get())}
        if self.page_image:
            self.render_page()

    def draw_signature_overlay(self):
        if not self.signature or not self.placement or not self.page_image: return
        pw, ph = self.page_image.size
        normx, normy = self.placement["x"], self.placement["y"]
        w = pw * self.size_var.get()/100
        ratio = self.signature.height/self.signature.width
        h = w*ratio
        x = self.page_origin[0]+normx*pw-w/2; y = self.page_origin[1]+normy*ph-h/2
        thumb = self.signature.copy()
        thumb.thumbnail((max(1,int(w)),max(1,int(h))))
        self.tk_sig = ImageTk.PhotoImage(thumb)
        self.canvas.create_image(x,y,anchor="nw",image=self.tk_sig,tags="sig")
        self.canvas.create_rectangle(x,y,x+thumb.width,y+thumb.height,outline="#2878d0",dash=(4,2),tags="sigbox")
        stamp = datetime.datetime.now()
        stamp_text = stamp.strftime("%d-%m-%Y  %H:%M")
        stamp_y = y + thumb.height + 3
        self.canvas.create_text(x + thumb.width / 2, stamp_y, text=stamp_text,
                                fill="#172b4d", font=("Segoe UI", max(7, int(pw * 0.012))),
                                anchor="n", tags="sigstamp")

    def start_drag(self, event):
        if self.placement_locked or not self.signature or not self.page_image: return
        self.drag_start = (event.x,event.y)

    def drag(self, event):
        if self.placement_locked or not self.drag_start: return
        ox,oy=self.page_origin; pw,ph=self.page_image.size
        x=max(ox,min(ox+pw,event.x)); y=max(oy,min(oy+ph,event.y))
        self.placement={"x":(x-ox)/pw,"y":(y-oy)/ph,"width_percent":float(self.size_var.get())}
        self.x_var.set(round(self.placement["x"]*100, 1))
        self.y_var.set(round(self.placement["y"]*100, 1))
        self.canvas.delete("sig"); self.canvas.delete("sigbox"); self.canvas.delete("sigstamp")
        self.draw_signature_overlay()

    def end_drag(self, event): self.drag_start=None

    def confirm_placement(self):
        if not self.files or not self.signature or not self.placement:
            messagebox.showwarning("Placement required","Add PDFs, choose a signature, and drag it onto the preview first."); return
        if not messagebox.askyesno("Confirm placement","Confirm this signature position and size for every PDF in this batch? The placement will be locked until you reset it."):
            return
        self.placement_locked=True
        self.status.config(text="Signature position, size and date/time placement confirmed and locked for this batch.")
        self.confirm_btn.config(state="disabled")
        self.size_slider.config(state="disabled")
        self.x_spin.config(state="disabled")
        self.y_spin.config(state="disabled")
        self.canvas.unbind("<Button-1>"); self.canvas.unbind("<B1-Motion>"); self.canvas.unbind("<ButtonRelease-1>")
        self.save_profile()

    def save_profile(self):
        if self.placement:
            PROFILE_FILE.write_text(json.dumps({"x":self.placement["x"],"y":self.placement["y"],"width_percent":float(self.size_var.get()),"page":self.preview_page}),encoding="utf-8")

    def make_output_name(self, source_path, batch_stamp):
        # Preserve the original document name, insert optional tag, then date and time.
        stem = Path(source_path).stem.strip()
        tag = (self.filename_text_var.get() if self.filename_text_var else "").strip()
        tag = re.sub(r"[<>:\"/\\|?*]+", "", tag)
        tag = re.sub(r"\s+", " ", tag).strip(" .-_")
        parts = [stem]
        if tag:
            parts.append(tag)
        parts.extend(batch_stamp)
        safe_stem = "-".join(parts)
        safe_stem = re.sub(r"\s+", " ", safe_stem).strip(" .")
        return safe_stem + ".pdf"

    def update_filename_preview(self):
        if not self.filename_preview: return
        now = datetime.datetime.now()
        stamp = (now.strftime("%d%m%y"), now.strftime("%H%M"))
        example_source = Path(self.files[0]).stem if self.files else "DGSPL_Darshan Salary Slip March"
        self.filename_preview.config(text="Example: " + self.make_output_name(example_source + ".pdf", stamp))

    def sign_batch(self):
        if not self.placement_locked:
            messagebox.showwarning("Placement not locked","Confirm and lock the placement before signing."); return
        if not self.output_dir:
            messagebox.showwarning("Output folder needed","Choose an output folder first."); return
        if not self.files: return
        x=self.placement["x"]; y=self.placement["y"]; width_pct=float(self.size_var.get())/100
        batch_now = datetime.datetime.now()
        visible_stamp = batch_now.strftime("%d-%m-%Y  %H:%M")
        batch_stamp = (batch_now.strftime("%d%m%y"), batch_now.strftime("%H%M"))
        done=[]; errors=[]
        for path in self.files:
            try:
                doc=fitz.open(path)
                if self.preview_page >= len(doc): raise ValueError("This PDF does not contain the selected page.")
                page=doc[self.preview_page]
                rect=page.rect
                sig_w=rect.width*width_pct
                sig_h=sig_w*self.signature.height/self.signature.width
                cx=x*rect.width; cy=y*rect.height
                box=fitz.Rect(cx-sig_w/2,cy-sig_h/2,cx+sig_w/2,cy+sig_h/2)
                if box.x0 < rect.x0 or box.y0 < rect.y0 or box.x1 > rect.x1 or box.y1 > rect.y1:
                    raise ValueError("Signature would extend outside the page. Adjust X, Y or size.")
                temp=APP_DIR/"signature_temp.png"
                self.signature.save(temp)
                page.insert_image(box, filename=str(temp), overlay=True, keep_proportion=True)
                # Print the local PC date and time immediately below the signature.
                gap = max(2.0, rect.width * 0.004)
                text_width = max(sig_w * 1.8, 105.0)
                text_width = min(text_width, rect.width - 8)
                text_height = max(12.0, rect.height * 0.022)
                text_top = box.y1 + gap
                text_left = max(rect.x0 + 4, min(cx - text_width / 2, rect.x1 - text_width - 4))
                text_box = fitz.Rect(text_left, text_top, text_left + text_width, min(rect.y1 - 2, text_top + text_height))
                if text_box.height < 8:
                    raise ValueError("Not enough room below the signature for the date/time. Move the signature higher.")
                font_size = max(6, min(9, rect.width * 0.012))
                page.insert_textbox(text_box, visible_stamp, fontsize=font_size, fontname="helv",
                                    color=(0.08, 0.12, 0.20), align=1, overlay=True)
                out=Path(self.output_dir)/self.make_output_name(path, batch_stamp)
                if out.exists():
                    out=out.with_name(out.stem + "-" + secrets.token_hex(2) + out.suffix)
                doc.save(str(out), garbage=4, deflate=True)
                doc.close(); done.append(out.name)
            except Exception as e: errors.append(f"{Path(path).name}: {e}")
        summary=f"Successfully signed: {len(done)} of {len(self.files)}"
        if errors: summary += "\n\nIssues:\n"+"\n".join(errors)
        messagebox.showinfo("Batch complete",summary)
        self.status.config(text=f"Batch complete: {len(done)} signed, {len(errors)} failed.")

    def change_password(self):
        old=simpledialog.askstring("Change password","Enter current password:",show="*")
        if old is None: return
        if not verify_password(old):
            messagebox.showerror("Incorrect password","Current password is incorrect."); return
        new=simpledialog.askstring("New password","Enter new password (minimum 8 characters):",show="*")
        if not new: return
        if len(new)<8:
            messagebox.showwarning("Password too short","Use at least 8 characters."); return
        confirm=simpledialog.askstring("Confirm new password","Re-enter new password:",show="*")
        if new != confirm:
            messagebox.showerror("Doesn't match","The new passwords do not match."); return
        set_password(new)
        messagebox.showinfo("Password changed","Your SignDesk password has been changed.")

    def lock_app(self):
        self.main.pack_forget()
        self.login()
        self.main.pack(fill="both",expand=True)

if __name__ == "__main__":
    root=tk.Tk()
    app=SignDesk(root)
    root.mainloop()
