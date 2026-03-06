import os
import io
import json
import base64
import tkinter as tk
from tkinter import scrolledtext
import pyautogui
from PIL import Image
from dotenv import load_dotenv
from groq import Groq
from pathlib import Path

# 1. SETUP & CONFIGURATION
dotenv_path = Path("D:\project_data\.env")
load_dotenv(dotenv_path=dotenv_path)


GROQ_API_KEY = os.getenv("GROQ_API_KEY")
GROQ_MODEL = os.getenv("GROQ_MODEL", "qwen/qwen3-vl-32b-instruct")
TARGET_LANGUAGE = os.getenv("TARGET_LANGUAGE", "English")

if not GROQ_API_KEY or GROQ_API_KEY == "your_groq_api_key_here":
    exit(1)

# 2. GUI FOR AREA SELECTION
class RegionSelector:
    def __init__(self):
        self.root = tk.Tk()
        self.root.attributes("-alpha", 0.3)
        self.root.attributes("-fullscreen", True)
        self.root.attributes("-topmost", True)
        self.root.config(cursor="cross")
        self.canvas = tk.Canvas(self.root, cursor="cross", bg="grey")
        self.canvas.pack(fill="both", expand=True)
        self.start_x = self.start_y = self.rect = self.selection = None
        self.canvas.bind("<ButtonPress-1>", self.on_button_press)
        self.canvas.bind("<B1-Motion>", self.on_move_press)
        self.canvas.bind("<ButtonRelease-1>", self.on_button_release)
        self.root.bind("<Escape>", lambda e: self.root.destroy())

    def on_button_press(self, event):
        self.start_x, self.start_y = event.x, event.y
        self.rect = self.canvas.create_rectangle(self.start_x, self.start_y, 1, 1, outline='red', width=2)

    def on_move_press(self, event):
        self.canvas.coords(self.rect, self.start_x, self.start_y, event.x, event.y)

    def on_button_release(self, event):
        x1, y1 = min(self.start_x, event.x), min(self.start_y, event.y)
        x2, y2 = max(self.start_x, event.x), max(self.start_y, event.y)
        if x2 - x1 > 5 and y2 - y1 > 5:
            self.selection = (x1, y1, x2 - x1, y2 - y1)
        self.root.destroy()

    def get_selection(self):
        self.root.mainloop()
        return self.selection

from tkinter import ttk

# 3. RESULT DISPLAY WINDOW
def show_results_popup(data):
    """ Creates a polished modern window to show the translations. """
    window = tk.Tk()
    window.title("Snap Translate - Results")
    window.geometry("650x750")
    window.configure(bg="#f8f9fa")
    window.attributes("-topmost", True)

    # Set window icon if possible, otherwise use colors
    try:
        window.iconbitmap(default=None)
    except:
        pass

    # Header Frame
    header_frame = tk.Frame(window, bg="#2c3e50", height=60)
    header_frame.pack(fill="x", side="top")
    header_frame.pack_propagate(False)
    
    header_label = tk.Label(header_frame, text="Snap Translate Results", 
                            font=("Segoe UI", 14, "bold"), fg="white", bg="#2c3e50")
    header_label.pack(pady=15)

    # Main Scrollable Area
    main_frame = tk.Frame(window, bg="#f8f9fa")
    main_frame.pack(fill="both", expand=True, padx=20, pady=20)
    
    txt = scrolledtext.ScrolledText(main_frame, wrap=tk.WORD, 
                                   font=("Segoe UI", 11), 
                                   bg="white", 
                                   fg="#333",
                                   relief="flat",
                                   padx=15, pady=15)
    txt.pack(fill="both", expand=True)
    
    # Configure Text Tags for styling
    txt.tag_configure("header", font=("Segoe UI", 12, "bold"), foreground="#2c3e50")
    txt.tag_configure("content", font=("Segoe UI", 11), foreground="#34495e", lmargin1=10, lmargin2=10)
    txt.tag_configure("sep", font=("Segoe UI", 10, "bold"), foreground="#95a5a6")

    originals = []
    translations = []
    
    for item in data:
        if isinstance(item, dict):
            originals.append(item.get("original", "").strip())
            translations.append(item.get("translated", "").strip())

    # Build the grouped content
    txt.insert(tk.END, "📄 ORIGINAL TEXT\n", "header")
    txt.insert(tk.END, "\n".join(filter(None, originals)) + "\n\n", "content")
    
    txt.insert(tk.END, "━"*50 + "\n\n", "sep")
    
    txt.insert(tk.END, f"🌍 TRANSLATED TEXT ({TARGET_LANGUAGE})\n", "header")
    txt.insert(tk.END, "\n".join(filter(None, translations)) + "\n", "content")

    all_translated_text = "\n".join(filter(None, translations))
    txt.configure(state='disabled')

    # Footer / Action Buttons
    footer_frame = tk.Frame(window, bg="#f8f9fa", pady=15)
    footer_frame.pack(fill="x", side="bottom")

    def copy_to_clipboard():
        window.clipboard_clear()
        window.clipboard_append(all_translated_text)
        copy_btn.config(text="✓ Copied!", bg="#27ae60")
        window.after(2000, lambda: copy_btn.config(text="Copy Translation", bg="#3498db"))

    copy_btn = tk.Button(footer_frame, text="Copy Translation", 
                         command=copy_to_clipboard, 
                         bg="#3498db", fg="white", 
                         font=("Segoe UI", 10, "bold"),
                         relief="flat", width=20, pady=8, cursor="hand2")
    copy_btn.pack(side="left", padx=50)

    close_btn = tk.Button(footer_frame, text="Close", 
                          command=window.destroy, 
                          bg="#95a5a6", fg="white", 
                          font=("Segoe UI", 10, "bold"),
                          relief="flat", width=15, pady=8, cursor="hand2")
    close_btn.pack(side="right", padx=50)

    # Simple Hover effects
    def on_enter(e, color): e.widget['background'] = color
    def on_leave(e, color): e.widget['background'] = color
    
    copy_btn.bind("<Enter>", lambda e: on_enter(e, "#2980b9"))
    copy_btn.bind("<Leave>", lambda e: on_leave(e, "#3498db"))
    close_btn.bind("<Enter>", lambda e: on_enter(e, "#7f8c8d"))
    close_btn.bind("<Leave>", lambda e: on_leave(e, "#95a5a6"))

    window.mainloop()

# 4. VISION & TRANSLATION LOGIC
def get_translation_data(image):
    buffered = io.BytesIO()
    image.save(buffered, format="PNG")
    base64_image = base64.b64encode(buffered.getvalue()).decode('utf-8')
    
    client = Groq(api_key=GROQ_API_KEY)
    prompt = (
        f"Extract all text from this image as full sentences. "
        f"Translate them to {TARGET_LANGUAGE}. "
        f"Return ONLY a JSON list of objects: [{{'original': '...', 'translated': '...'}}]."
    )

    try:
        completion = client.chat.completions.create(
            model=GROQ_MODEL,
            messages=[{"role": "user", "content": [{"type": "text", "text": prompt}, {"type": "image_url", "image_url": {"url": f"data:image/png;base64,{base64_image}"}}]}],
            response_format={"type": "json_object"},
            temperature=0.1
        )
        data = json.loads(completion.choices[0].message.content)
        if isinstance(data, list): return data
        for v in data.values():
            if isinstance(v, list): return v
        return []
    except:
        return []

# 5. MAIN
def main():
    region = RegionSelector().get_selection()
    if not region: return

    screenshot = pyautogui.screenshot(region=region)
    data = get_translation_data(screenshot)
    
    if data:
        show_results_popup(data)

if __name__ == "__main__":
    main()
