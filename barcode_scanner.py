"""Barcode Scanner desktop app. Python 3.10+."""
import csv
import threading
import tkinter as tk
from datetime import datetime
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

import cv2
import numpy as np
import zxingcpp
from PIL import Image, ImageTk

IMAGE_EXTENSIONS = {'.png', '.jpg', '.jpeg', '.bmp', '.tif', '.tiff', '.webp'}


class BarcodeScanner(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title('Barcode Scanner | Python Fundamentals & Automation')
        self.geometry('1130x740')
        self.minsize(850, 570)
        self.configure(bg='#edf2f9')
        self.camera = None
        self.running = False
        self.frame_photo = None
        self.history = []
        self.seen = set()
        self.last_value = ''
        self.camera_index = tk.StringVar(value='0')
        self.status = tk.StringVar(value='Ready — choose camera or image')
        self._build_ui()
        self.protocol('WM_DELETE_WINDOW', self._close)

    def _build_ui(self):
        style = ttk.Style(self)
        style.theme_use('clam')
        style.configure('Treeview', rowheight=29, font=('Arial', 10), background='white', fieldbackground='white')
        style.configure('Treeview.Heading', font=('Arial', 10, 'bold'))
        header = tk.Frame(self, bg='#10284b', height=80)
        header.pack(fill='x')
        tk.Label(header, text='▥  BARCODE SCANNER', font=('Arial', 21, 'bold'), bg='#10284b', fg='white').pack(side='left', padx=24, pady=19)
        tk.Label(header, text='Camera • Image • Batch • Export', font=('Arial', 11), bg='#10284b', fg='#bcd2f1').pack(side='right', padx=25)

        body = tk.Frame(self, bg='#edf2f9')
        body.pack(fill='both', expand=True, padx=16, pady=16)
        left = tk.Frame(body, bg='white', highlightbackground='#d5deec', highlightthickness=1)
        left.pack(side='left', fill='both', expand=True, padx=(0, 12))
        right = tk.Frame(body, bg='white', width=400, highlightbackground='#d5deec', highlightthickness=1)
        right.pack(side='right', fill='both')
        right.pack_propagate(False)

        tk.Label(left, text='Live camera / image preview', bg='white', fg='#10284b', font=('Arial', 14, 'bold')).pack(anchor='w', padx=16, pady=(16, 10))
        self.preview = tk.Label(left, text='Camera is stopped\n\nStart Camera or Scan Image', bg='#172a44', fg='#dce9fb', font=('Arial', 15), height=16)
        self.preview.pack(fill='both', expand=True, padx=16, pady=(0, 12))

        controls = tk.Frame(left, bg='white')
        controls.pack(fill='x', padx=16, pady=(0, 12))
        tk.Label(controls, text='Camera index:', bg='white').pack(side='left')
        ttk.Combobox(controls, textvariable=self.camera_index, values=['0', '1', '2', '3'], width=4, state='readonly').pack(side='left', padx=8)
        self.start_btn = ttk.Button(controls, text='Start Camera', command=self.start_camera)
        self.start_btn.pack(side='left', padx=3)
        ttk.Button(controls, text='Stop', command=self.stop_camera).pack(side='left', padx=3)
        actions = tk.Frame(left, bg='white')
        actions.pack(fill='x', padx=16, pady=(0, 17))
        ttk.Button(actions, text='Scan Image', command=self.scan_image).pack(side='left', padx=(0, 7))
        ttk.Button(actions, text='Batch Scan Folder', command=self.batch_scan).pack(side='left', padx=7)
        ttk.Button(actions, text='Clear History', command=self.clear_history).pack(side='right')

        tk.Label(right, text='Latest scan', bg='#10284b', fg='white', font=('Arial', 14, 'bold'), anchor='w', padx=14, pady=12).pack(fill='x')
        self.value_var = tk.StringVar(value='No barcode detected yet')
        self.format_var = tk.StringVar(value='Format: —')
        tk.Label(right, textvariable=self.value_var, bg='#e8f8ee', fg='#0c6233', font=('Arial', 13, 'bold'), wraplength=360, justify='left', anchor='w', padx=12, pady=16).pack(fill='x', padx=12, pady=(12, 4))
        tk.Label(right, textvariable=self.format_var, bg='white', fg='#435a78', anchor='w').pack(fill='x', padx=16, pady=(0, 10))
        ttk.Button(right, text='Copy Latest Value', command=self.copy_latest).pack(anchor='w', padx=14, pady=(0, 14))
        tk.Label(right, text='Scan history', bg='#10284b', fg='white', font=('Arial', 14, 'bold'), anchor='w', padx=14, pady=12).pack(fill='x')
        table_frame = tk.Frame(right, bg='white')
        table_frame.pack(fill='both', expand=True, padx=12, pady=12)
        self.table = ttk.Treeview(table_frame, columns=('value', 'format', 'time'), show='headings', selectmode='browse')
        self.table.heading('value', text='Code / Content')
        self.table.heading('format', text='Type')
        self.table.heading('time', text='Time')
        self.table.column('value', width=180, minwidth=90)
        self.table.column('format', width=95, minwidth=65)
        self.table.column('time', width=80, minwidth=60)
        scroll = ttk.Scrollbar(table_frame, orient='vertical', command=self.table.yview)
        self.table.configure(yscrollcommand=scroll.set)
        self.table.pack(side='left', fill='both', expand=True)
        scroll.pack(side='right', fill='y')
        self.table.bind('<<TreeviewSelect>>', self.select_history)
        footer = tk.Frame(right, bg='white')
        footer.pack(fill='x', padx=12, pady=(0, 14))
        ttk.Button(footer, text='Export CSV', command=self.export_csv).pack(side='left', padx=(0, 8))
        ttk.Button(footer, text='Save Latest TXT', command=self.save_latest).pack(side='left')
        tk.Label(self, textvariable=self.status, bg='#dce8f6', fg='#193b64', anchor='w', padx=18, pady=9).pack(fill='x', side='bottom')

    @staticmethod
    def decode(frame):
        # OpenCV uses BGR; ZXing-C++ accepts an 8-bit RGB array.
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        return zxingcpp.read_barcodes(rgb)

    def record(self, result, source):
        value = result.text
        if not value:
            return
        fmt = str(result.format).replace('BarcodeFormat.', '')
        key = (fmt, value)
        self.last_value = value
        self.value_var.set(value)
        self.format_var.set(f'Format: {fmt} | Source: {source}')
        if key not in self.seen:
            self.seen.add(key)
            timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            self.history.append((value, fmt, timestamp, source))
            self.table.insert('', 'end', values=(value, fmt, timestamp[11:]))
        self.status.set(f'Detected {fmt} | Unique scans: {len(self.history)}')

    def display_frame(self, frame):
        if frame is None:
            return
        h, w = frame.shape[:2]
        target_w = max(350, self.preview.winfo_width() - 8)
        target_h = max(260, self.preview.winfo_height() - 8)
        scale = min(target_w / w, target_h / h, 1.8)
        resized = cv2.resize(frame, (max(1, int(w * scale)), max(1, int(h * scale))))
        image = Image.fromarray(cv2.cvtColor(resized, cv2.COLOR_BGR2RGB))
        self.frame_photo = ImageTk.PhotoImage(image)
        self.preview.configure(image=self.frame_photo, text='')

    def scan_frame(self, frame, source):
        results = self.decode(frame)
        for result in results:
            self.record(result, source)
            try:
                pts = result.position
                corners = [(int(pts.top_left.x), int(pts.top_left.y)),
                           (int(pts.top_right.x), int(pts.top_right.y)),
                           (int(pts.bottom_right.x), int(pts.bottom_right.y)),
                           (int(pts.bottom_left.x), int(pts.bottom_left.y))]
                cv2.polylines(frame, [np.array(corners, dtype=np.int32)], True, (50, 220, 90), 3)
            except (AttributeError, TypeError, ValueError):
                pass
        return frame, len(results)

    def start_camera(self):
        if self.running:
            return
        try:
            index = int(self.camera_index.get())
            camera = cv2.VideoCapture(index)
            if not camera.isOpened():
                camera.release()
                raise RuntimeError('Cannot access camera. Check permissions and camera index.')
            self.camera = camera
            self.running = True
            self.status.set('Camera started — point a barcode at the camera')
            self.after(30, self.camera_tick)
        except Exception as exc:
            messagebox.showerror('Camera error', str(exc))

    def camera_tick(self):
        if not self.running or self.camera is None:
            return
        ok, frame = self.camera.read()
        if ok:
            try:
                frame, _ = self.scan_frame(frame, 'Camera')
                self.display_frame(frame)
            except Exception as exc:
                self.status.set(f'Scan error: {exc}')
        else:
            self.status.set('Unable to read a camera frame')
        if self.running:
            self.after(65, self.camera_tick)

    def stop_camera(self):
        self.running = False
        if self.camera is not None:
            self.camera.release()
            self.camera = None
        self.status.set('Camera stopped')

    def scan_image(self):
        filename = filedialog.askopenfilename(title='Select barcode image', filetypes=[('Image files', '*.png *.jpg *.jpeg *.bmp *.tif *.tiff *.webp'), ('All files', '*.*')])
        if not filename:
            return
        self.stop_camera()
        frame = cv2.imread(filename)
        if frame is None:
            messagebox.showerror('Invalid image', 'Could not open the selected image.')
            return
        try:
            frame, count = self.scan_frame(frame, Path(filename).name)
            self.display_frame(frame)
            self.status.set(f'{count} barcode(s) detected in {Path(filename).name}')
            if count == 0:
                messagebox.showinfo('No barcode', 'No supported barcode was found in this image.')
        except Exception as exc:
            messagebox.showerror('Scan failed', str(exc))

    def batch_scan(self):
        folder = filedialog.askdirectory(title='Choose folder of barcode images')
        if not folder:
            return
        self.stop_camera()
        files = [p for p in Path(folder).iterdir() if p.is_file() and p.suffix.lower() in IMAGE_EXTENSIONS]
        if not files:
            messagebox.showinfo('No images', 'The selected folder contains no supported image files.')
            return
        # Batch work happens in a worker thread; UI updates stay on Tk's main thread.
        self.status.set(f'Scanning {len(files)} image(s)...')
        def worker():
            found = []
            errors = 0
            for path in files:
                try:
                    frame = cv2.imread(str(path))
                    if frame is None:
                        errors += 1
                        continue
                    for result in self.decode(frame):
                        found.append((result, path.name))
                except Exception:
                    errors += 1
            self.after(0, lambda: self.finish_batch(found, len(files), errors))
        threading.Thread(target=worker, daemon=True).start()

    def finish_batch(self, found, total, errors):
        for result, filename in found:
            self.record(result, filename)
        self.status.set(f'Batch complete: {len(found)} detection(s), {total} images, {errors} unreadable')
        messagebox.showinfo('Batch complete', f'Images scanned: {total}\nDetections: {len(found)}\nUnreadable: {errors}')

    def select_history(self, _event):
        selection = self.table.selection()
        if selection:
            values = self.table.item(selection[0], 'values')
            self.last_value = values[0]
            self.value_var.set(values[0])
            self.format_var.set(f'Format: {values[1]}')

    def copy_latest(self):
        if not self.last_value:
            messagebox.showinfo('Nothing to copy', 'Scan a barcode first.')
            return
        self.clipboard_clear()
        self.clipboard_append(self.last_value)
        self.status.set('Barcode content copied to clipboard')

    def save_latest(self):
        if not self.last_value:
            messagebox.showinfo('Nothing to save', 'Scan a barcode first.')
            return
        path = filedialog.asksaveasfilename(defaultextension='.txt', filetypes=[('Text file', '*.txt')])
        if path:
            try:
                Path(path).write_text(self.last_value, encoding='utf-8')
                self.status.set(f'Saved {path}')
            except OSError as exc:
                messagebox.showerror('Save error', str(exc))

    def export_csv(self):
        if not self.history:
            messagebox.showinfo('Empty history', 'There are no scans to export.')
            return
        path = filedialog.asksaveasfilename(defaultextension='.csv', filetypes=[('CSV file', '*.csv')])
        if path:
            try:
                with open(path, 'w', newline='', encoding='utf-8-sig') as file:
                    writer = csv.writer(file)
                    writer.writerow(['Value', 'Format', 'Timestamp', 'Source'])
                    writer.writerows(self.history)
                self.status.set(f'Exported {len(self.history)} scans to CSV')
            except OSError as exc:
                messagebox.showerror('Export error', str(exc))

    def clear_history(self):
        if self.history and not messagebox.askyesno('Clear history', 'Remove all scan history from this session?'):
            return
        self.history.clear()
        self.seen.clear()
        for item in self.table.get_children():
            self.table.delete(item)
        self.last_value = ''
        self.value_var.set('No barcode detected yet')
        self.format_var.set('Format: —')
        self.status.set('History cleared')

    def _close(self):
        self.stop_camera()
        self.destroy()


if __name__ == '__main__':
    BarcodeScanner().mainloop()
