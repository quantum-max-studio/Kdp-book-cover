"""
Amazon KDP Coloring Book Interior & Cover Creator
Main GUI Application - Full Featured Version

Features:
- Interior page creation with placeholders
- Cover creator with spine calculator
- Save/Load projects
- Image rotation and enhancement
- Page numbering
- Batch import
- Full preview
- 300 DPI PDF export
"""

import tkinter as tk
from tkinter import ttk, filedialog, messagebox, colorchooser
from PIL import Image, ImageTk, ImageDraw, ImageEnhance
import os
import json
import threading
from pathlib import Path
from datetime import datetime

from kdp_sizes import get_size_names, get_size_dimensions, PRINT_DPI
from image_processor import ImageProcessor, validate_image
from pdf_generator import PDFGenerator
from cover_calculator import KDPCoverCalculator, get_paper_types, PAPER_TYPES
from cover_generator import CoverGenerator
from ai_agent import AIBookAgent


class ImagePlaceholder(tk.Frame):
    """A single image placeholder widget"""
    
    def __init__(self, parent, index, callbacks, size=(140, 170)):
        super().__init__(parent, bg='#f0f0f0', relief='solid', bd=1)
        
        self.index = index
        self.callbacks = callbacks  # dict with on_added, on_removed, on_selected
        self.image_path = None
        self.thumbnail = None
        self.size = size
        self.is_selected = False
        self.rotation = 0  # 0, 90, 180, 270
        
        self.setup_ui()
        
    def setup_ui(self):
        self.config(width=self.size[0], height=self.size[1])
        self.pack_propagate(False)
        
        self.content_frame = tk.Frame(self, bg='#f9f9f9')
        self.content_frame.pack(fill=tk.BOTH, expand=True, padx=2, pady=2)
        
        self.canvas = tk.Canvas(
            self.content_frame,
            width=self.size[0] - 10,
            height=self.size[1] - 40,
            bg='white',
            highlightthickness=2,
            highlightbackground='#ddd'
        )
        self.canvas.pack(pady=5)
        
        self.draw_empty_placeholder()
        
        self.label = tk.Label(
            self.content_frame,
            text=f"Page {self.index + 1}",
            font=('Segoe UI', 9),
            bg='#f9f9f9',
            fg='#666'
        )
        self.label.pack()
        
        self.canvas.bind('<Button-1>', self.on_click)
        self.canvas.bind('<Double-Button-1>', self.on_double_click)
        self.bind('<Button-1>', self.on_click)
        
    def draw_empty_placeholder(self):
        self.canvas.delete('all')
        w = self.size[0] - 10
        h = self.size[1] - 40
        
        self.canvas.create_rectangle(5, 5, w-5, h-5, outline='#ccc', dash=(4, 4))
        cx, cy = w // 2, h // 2
        self.canvas.create_line(cx - 15, cy, cx + 15, cy, fill='#aaa', width=3)
        self.canvas.create_line(cx, cy - 15, cx, cy + 15, fill='#aaa', width=3)
        self.canvas.create_text(cx, cy + 35, text="Click to add", font=('Segoe UI', 8), fill='#999')
        
    def set_image(self, image_path, rotation=0):
        self.image_path = image_path
        self.rotation = rotation
        
        try:
            img = Image.open(image_path)
            
            if img.mode != 'RGB':
                if img.mode in ('RGBA', 'P'):
                    background = Image.new('RGB', img.size, 'white')
                    if img.mode == 'P':
                        img = img.convert('RGBA')
                    if img.mode == 'RGBA':
                        background.paste(img, mask=img.split()[-1])
                    img = background
                else:
                    img = img.convert('RGB')
            
            # Apply rotation
            if rotation:
                img = img.rotate(-rotation, expand=True)
            
            thumb_size = (self.size[0] - 20, self.size[1] - 50)
            img.thumbnail(thumb_size, Image.Resampling.LANCZOS)
            
            self.thumbnail = ImageTk.PhotoImage(img)
            
            self.canvas.delete('all')
            self.canvas.create_image(
                (self.size[0] - 10) // 2,
                (self.size[1] - 40) // 2,
                image=self.thumbnail
            )
            
            filename = os.path.basename(image_path)
            if len(filename) > 15:
                filename = filename[:12] + '...'
            rot_indicator = f" ↻{rotation}°" if rotation else ""
            self.label.config(text=f"{self.index + 1}. {filename}{rot_indicator}")
            
        except Exception as e:
            print(f"Error loading image: {e}")
            self.draw_empty_placeholder()
            
    def clear_image(self):
        self.image_path = None
        self.thumbnail = None
        self.is_selected = False
        self.rotation = 0
        self.draw_empty_placeholder()
        self.label.config(text=f"Page {self.index + 1}")
        self.update_selection_visual()
        
    def on_click(self, event=None):
        if self.image_path:
            self.callbacks['on_selected'](self.index)
        else:
            self.browse_for_image()
            
    def on_double_click(self, event=None):
        self.browse_for_image()
        
    def browse_for_image(self):
        filetypes = [
            ("Image files", "*.png *.jpg *.jpeg *.bmp *.tiff *.gif"),
            ("All files", "*.*")
        ]
        file_path = filedialog.askopenfilename(title="Select Image", filetypes=filetypes)
        
        if file_path:
            is_valid, error = validate_image(file_path)
            if is_valid:
                self.set_image(file_path)
                self.callbacks['on_added'](self.index, file_path)
            else:
                messagebox.showerror("Invalid Image", f"Could not load image:\n{error}")
                
    def set_selected(self, selected):
        self.is_selected = selected
        self.update_selection_visual()
        
    def update_selection_visual(self):
        if self.is_selected:
            self.canvas.config(highlightbackground='#3498db', highlightthickness=3)
        else:
            self.canvas.config(highlightbackground='#ddd', highlightthickness=2)


class KDPBookCreator:
    """Main application with tabbed interface"""
    
    def __init__(self, root):
        self.root = root
        self.root.title("Amazon KDP Book Creator Pro")
        self.root.geometry("1400x900")
        self.root.minsize(1200, 800)
        
        # Data
        self.image_paths = []
        self.image_rotations = {}  # {index: rotation_degrees}
        self.image_enhancements = {}  # {index: {brightness, contrast}}
        self.placeholders = []
        self.processor = ImageProcessor(PRINT_DPI)
        self.generator = PDFGenerator(PRINT_DPI)
        self.cover_generator = CoverGenerator(PRINT_DPI)
        
        # Interior variables
        self.selected_size = tk.StringVar(value="8.5 x 8.5 in")
        self.border_size = tk.DoubleVar(value=2.0)
        self.insert_blanks = tk.BooleanVar(value=True)
        self.add_page_numbers = tk.BooleanVar(value=False)
        self.include_bleed = tk.BooleanVar(value=False)
        self.selected_index = tk.IntVar(value=-1)
        
        # Cover variables
        self.cover_front_path = tk.StringVar()
        self.cover_back_path = tk.StringVar()
        self.spine_color = tk.StringVar(value="#2C3E50")
        self.spine_text = tk.StringVar()
        self.spine_text_color = tk.StringVar(value="#FFFFFF")
        self.paper_type = tk.StringVar(value="White Paper")
        self.page_count = tk.IntVar(value=50)
        
        # AI variables
        self.ai_api_key = tk.StringVar(value="")
        self.ai_prompt = tk.StringVar(value="")
        self.ai_book_type = tk.StringVar(value="Story Book")
        self.ai_page_count = tk.IntVar(value=24)
        self.ai_font = tk.StringVar(value="Helvetica")
        self.ai_agent = AIBookAgent()
        
        # Build UI
        self.setup_styles()
        self.create_widgets()
        
    def setup_styles(self):
        style = ttk.Style()
        style.theme_use('clam')
        
        style.configure('Title.TLabel', font=('Segoe UI', 20, 'bold'), foreground='#2c3e50')
        style.configure('Subtitle.TLabel', font=('Segoe UI', 11), foreground='#7f8c8d')
        style.configure('Header.TLabel', font=('Segoe UI', 12, 'bold'), foreground='#34495e')
        style.configure('Info.TLabel', font=('Segoe UI', 10), foreground='#555')
        
        style.configure('Action.TButton', font=('Segoe UI', 10, 'bold'), padding=8)
        style.configure('Generate.TButton', font=('Segoe UI', 12, 'bold'), padding=10)
        
        style.configure('TNotebook.Tab', font=('Segoe UI', 11, 'bold'), padding=[20, 10])
        
    def create_widgets(self):
        # Main container
        main_frame = ttk.Frame(self.root, padding=10)
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # Header with controls
        self.create_header(main_frame)
        
        # Notebook (tabs)
        self.notebook = ttk.Notebook(main_frame)
        self.notebook.pack(fill=tk.BOTH, expand=True, pady=(10, 0))
        
        # Interior Tab
        self.interior_frame = ttk.Frame(self.notebook, padding=10)
        self.notebook.add(self.interior_frame, text="📄 Interior Pages")
        self.create_interior_tab()
        
        # Cover Tab
        self.cover_frame = ttk.Frame(self.notebook, padding=10)
        self.notebook.add(self.cover_frame, text="📕 Cover Creator")
        self.create_cover_tab()
        
        # AI Generator Tab (New)
        self.ai_frame = ttk.Frame(self.notebook, padding=10)
        self.notebook.add(self.ai_frame, text="🤖 AI Generator")
        self.create_ai_tab()
        
        # Bottom bar
        self.create_bottom_bar(main_frame)
        
    def create_header(self, parent):
        header = ttk.Frame(parent)
        header.pack(fill=tk.X)
        
        # Title
        ttk.Label(header, text="📚 Amazon KDP Book Creator Pro", style='Title.TLabel').pack(side=tk.LEFT)
        
        # Window controls
        control_frame = tk.Frame(header, bg='#f5f6fa')
        control_frame.pack(side=tk.RIGHT)
        
        btn_style = {'font': ('Segoe UI', 12), 'width': 4, 'height': 1, 'relief': 'flat', 'cursor': 'hand2'}
        
        tk.Button(control_frame, text="✕", bg='#e74c3c', fg='white', command=self.close_app, **btn_style).pack(side=tk.RIGHT, padx=2)
        tk.Button(control_frame, text="□", bg='#3498db', fg='white', command=self.toggle_maximize, **btn_style).pack(side=tk.RIGHT, padx=2)
        tk.Button(control_frame, text="−", bg='#95a5a6', fg='white', command=self.root.iconify, **btn_style).pack(side=tk.RIGHT, padx=2)
        
        # Project controls
        project_frame = ttk.Frame(header)
        project_frame.pack(side=tk.RIGHT, padx=20)
        
        ttk.Button(project_frame, text="💾 Save Project", command=self.save_project).pack(side=tk.LEFT, padx=5)
        ttk.Button(project_frame, text="📂 Load Project", command=self.load_project).pack(side=tk.LEFT, padx=5)
        
    def create_interior_tab(self):
        # Split into left settings, middle placeholders, right preview
        content = ttk.Frame(self.interior_frame)
        content.pack(fill=tk.BOTH, expand=True)
        
        # Left - Settings
        self.create_interior_settings(content)
        
        # Middle - Placeholders
        self.create_placeholder_panel(content)
        
        # Right - Preview & Tools
        self.create_interior_tools(content)
        
    def create_interior_settings(self, parent):
        settings = ttk.LabelFrame(parent, text="📐 Book Settings", padding=10)
        settings.pack(side=tk.LEFT, fill=tk.Y, padx=(0, 10))
        
        # Book Size
        ttk.Label(settings, text="Book Size:", style='Header.TLabel').pack(anchor=tk.W)
        size_combo = ttk.Combobox(settings, textvariable=self.selected_size, values=get_size_names(), state='readonly', width=20)
        size_combo.pack(fill=tk.X, pady=(5, 10))
        size_combo.bind('<<ComboboxSelected>>', self.on_settings_changed)
        
        self.size_info = ttk.Label(settings, text="", style='Info.TLabel')
        self.size_info.pack(anchor=tk.W)
        
        # Border
        ttk.Label(settings, text="Border Size (inches):", style='Header.TLabel').pack(anchor=tk.W, pady=(10, 0))
        border_frame = ttk.Frame(settings)
        border_frame.pack(fill=tk.X, pady=5)
        ttk.Spinbox(border_frame, from_=0.5, to=4.0, increment=0.25, textvariable=self.border_size, width=8).pack(side=tk.LEFT)
        ttk.Label(border_frame, text=" total").pack(side=tk.LEFT)
        
        self.interior_info = ttk.Label(settings, text="", style='Info.TLabel')
        self.interior_info.pack(anchor=tk.W)
        
        # Options
        ttk.Separator(settings, orient=tk.HORIZONTAL).pack(fill=tk.X, pady=10)
        ttk.Label(settings, text="Options:", style='Header.TLabel').pack(anchor=tk.W)
        
        ttk.Checkbutton(settings, text="Insert blank pages", variable=self.insert_blanks).pack(anchor=tk.W)
        ttk.Checkbutton(settings, text="Add page numbers", variable=self.add_page_numbers).pack(anchor=tk.W)
        ttk.Checkbutton(settings, text="Include bleed (0.125\")", variable=self.include_bleed).pack(anchor=tk.W)
        
        # Quality info
        ttk.Separator(settings, orient=tk.HORIZONTAL).pack(fill=tk.X, pady=10)
        ttk.Label(settings, text=f"🎯 Output: {PRINT_DPI} DPI", style='Header.TLabel', foreground='#27ae60').pack(anchor=tk.W)
        
        self.update_size_info()
        
    def create_placeholder_panel(self, parent):
        placeholder_frame = ttk.LabelFrame(parent, text="🖼️ Coloring Pages", padding=10)
        placeholder_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=10)
        
        # Toolbar
        toolbar = ttk.Frame(placeholder_frame)
        toolbar.pack(fill=tk.X, pady=(0, 10))
        
        ttk.Button(toolbar, text="📁 Import Images", command=self.import_images).pack(side=tk.LEFT, padx=2)
        ttk.Button(toolbar, text="📂 Import Folder", command=self.import_folder).pack(side=tk.LEFT, padx=2)
        ttk.Button(toolbar, text="🗑️ Remove", command=self.remove_selected).pack(side=tk.LEFT, padx=2)
        ttk.Button(toolbar, text="🗑️ Clear All", command=self.clear_all).pack(side=tk.LEFT, padx=2)
        
        self.count_label = ttk.Label(placeholder_frame, text="0 images • 0 pages", style='Info.TLabel')
        self.count_label.pack(anchor=tk.W)
        
        # Scrollable area
        canvas_container = ttk.Frame(placeholder_frame)
        canvas_container.pack(fill=tk.BOTH, expand=True)
        
        self.placeholder_canvas = tk.Canvas(canvas_container, bg='#f9f9f9', highlightthickness=0)
        scrollbar_y = ttk.Scrollbar(canvas_container, orient=tk.VERTICAL, command=self.placeholder_canvas.yview)
        
        self.placeholder_canvas.configure(yscrollcommand=scrollbar_y.set)
        scrollbar_y.pack(side=tk.RIGHT, fill=tk.Y)
        self.placeholder_canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        
        self.placeholder_inner = tk.Frame(self.placeholder_canvas, bg='#f9f9f9')
        self.placeholder_canvas.create_window((0, 0), window=self.placeholder_inner, anchor='nw')
        self.placeholder_inner.bind('<Configure>', lambda e: self.placeholder_canvas.configure(scrollregion=self.placeholder_canvas.bbox('all')))
        
        self.add_empty_placeholder()
        
    def create_interior_tools(self, parent):
        tools = ttk.LabelFrame(parent, text="🛠️ Tools", padding=10)
        tools.pack(side=tk.LEFT, fill=tk.Y, padx=(10, 0))
        
        # Image tools
        ttk.Label(tools, text="Selected Image", style='Header.TLabel').pack(anchor=tk.W)
        
        ttk.Button(tools, text="↻ Rotate 90°", command=lambda: self.rotate_selected(90)).pack(fill=tk.X, pady=2)
        ttk.Button(tools, text="↺ Rotate -90°", command=lambda: self.rotate_selected(-90)).pack(fill=tk.X, pady=2)
        
        ttk.Separator(tools, orient=tk.HORIZONTAL).pack(fill=tk.X, pady=10)
        
        ttk.Label(tools, text="Reorder", style='Header.TLabel').pack(anchor=tk.W)
        ttk.Button(tools, text="⬆️ Move Up", command=self.move_up).pack(fill=tk.X, pady=2)
        ttk.Button(tools, text="⬇️ Move Down", command=self.move_down).pack(fill=tk.X, pady=2)
        
        ttk.Separator(tools, orient=tk.HORIZONTAL).pack(fill=tk.X, pady=10)
        
        # Mini preview
        ttk.Label(tools, text="Preview", style='Header.TLabel').pack(anchor=tk.W)
        self.mini_canvas = tk.Canvas(tools, width=180, height=200, bg='#ecf0f1', highlightthickness=1)
        self.mini_canvas.pack(pady=5)
        
        ttk.Separator(tools, orient=tk.HORIZONTAL).pack(fill=tk.X, pady=10)
        
        # Generate button
        ttk.Button(tools, text="📄 Generate Interior PDF", command=self.generate_interior_pdf, style='Generate.TButton').pack(fill=tk.X, pady=5)
        
    def create_cover_tab(self):
        content = ttk.Frame(self.cover_frame)
        content.pack(fill=tk.BOTH, expand=True)
        
        # Left - Settings
        settings = ttk.LabelFrame(content, text="📐 Cover Settings", padding=10)
        settings.pack(side=tk.LEFT, fill=tk.Y, padx=(0, 10))
        
        # Same book size as interior
        ttk.Label(settings, text="Book Size:", style='Header.TLabel').pack(anchor=tk.W)
        ttk.Label(settings, textvariable=self.selected_size, style='Info.TLabel').pack(anchor=tk.W)
        
        ttk.Separator(settings, orient=tk.HORIZONTAL).pack(fill=tk.X, pady=10)
        
        # Page count
        ttk.Label(settings, text="Total Page Count:", style='Header.TLabel').pack(anchor=tk.W)
        page_frame = ttk.Frame(settings)
        page_frame.pack(fill=tk.X, pady=5)
        ttk.Spinbox(page_frame, from_=24, to=800, textvariable=self.page_count, width=10, command=self.update_cover_dimensions).pack(side=tk.LEFT)
        ttk.Button(page_frame, text="Auto", command=self.auto_page_count).pack(side=tk.LEFT, padx=5)
        
        # Paper type
        ttk.Label(settings, text="Paper Type:", style='Header.TLabel').pack(anchor=tk.W, pady=(10, 0))
        paper_combo = ttk.Combobox(settings, textvariable=self.paper_type, values=get_paper_types(), state='readonly', width=20)
        paper_combo.pack(fill=tk.X, pady=5)
        paper_combo.bind('<<ComboboxSelected>>', lambda e: self.update_cover_dimensions())
        
        ttk.Separator(settings, orient=tk.HORIZONTAL).pack(fill=tk.X, pady=10)
        
        # Cover dimensions display
        ttk.Label(settings, text="Cover Dimensions:", style='Header.TLabel').pack(anchor=tk.W)
        self.cover_dims_label = ttk.Label(settings, text="", style='Info.TLabel')
        self.cover_dims_label.pack(anchor=tk.W)
        
        self.spine_width_label = ttk.Label(settings, text="", style='Info.TLabel', foreground='#27ae60')
        self.spine_width_label.pack(anchor=tk.W)
        
        self.update_cover_dimensions()
        
        # Middle - Cover images
        cover_images = ttk.LabelFrame(content, text="📷 Cover Images", padding=10)
        cover_images.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=10)
        
        # Front cover
        front_frame = ttk.LabelFrame(cover_images, text="Front Cover", padding=5)
        front_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=5)
        
        self.front_preview = tk.Canvas(front_frame, width=200, height=250, bg='#ecf0f1')
        self.front_preview.pack(pady=5)
        self.front_preview.create_text(100, 125, text="Click to add\nFront Cover", font=('Segoe UI', 10), fill='#999', justify='center')
        self.front_preview.bind('<Button-1>', lambda e: self.select_cover_image('front'))
        
        ttk.Button(front_frame, text="📁 Select Front Cover", command=lambda: self.select_cover_image('front')).pack(fill=tk.X)
        
        # Spine
        spine_frame = ttk.LabelFrame(cover_images, text="Spine", padding=5)
        spine_frame.pack(side=tk.LEFT, fill=tk.Y, padx=5)
        
        ttk.Label(spine_frame, text="Color:", style='Header.TLabel').pack(anchor=tk.W)
        
        self.spine_color_preview = tk.Canvas(spine_frame, width=60, height=30, bg=self.spine_color.get(), highlightthickness=1)
        self.spine_color_preview.pack(pady=5)
        self.spine_color_preview.bind('<Button-1>', self.choose_spine_color)
        
        ttk.Button(spine_frame, text="Choose Color", command=self.choose_spine_color).pack(fill=tk.X, pady=2)
        
        ttk.Label(spine_frame, text="Spine Text:", style='Header.TLabel').pack(anchor=tk.W, pady=(10, 0))
        ttk.Entry(spine_frame, textvariable=self.spine_text, width=15).pack(fill=tk.X, pady=5)
        
        ttk.Label(spine_frame, text="Text Color:").pack(anchor=tk.W)
        self.text_color_preview = tk.Canvas(spine_frame, width=60, height=20, bg=self.spine_text_color.get(), highlightthickness=1)
        self.text_color_preview.pack(pady=2)
        self.text_color_preview.bind('<Button-1>', self.choose_text_color)
        
        # Back cover
        back_frame = ttk.LabelFrame(cover_images, text="Back Cover", padding=5)
        back_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=5)
        
        self.back_preview = tk.Canvas(back_frame, width=200, height=250, bg='#ecf0f1')
        self.back_preview.pack(pady=5)
        self.back_preview.create_text(100, 125, text="Click to add\nBack Cover", font=('Segoe UI', 10), fill='#999', justify='center')
        self.back_preview.bind('<Button-1>', lambda e: self.select_cover_image('back'))
        
        ttk.Button(back_frame, text="📁 Select Back Cover", command=lambda: self.select_cover_image('back')).pack(fill=tk.X)
        
        # Right - Preview & Generate
        preview_frame = ttk.LabelFrame(content, text="👁️ Cover Preview", padding=10)
        preview_frame.pack(side=tk.LEFT, fill=tk.BOTH, padx=(10, 0))
        
        self.cover_preview_canvas = tk.Canvas(preview_frame, width=350, height=250, bg='#bdc3c7')
        self.cover_preview_canvas.pack(pady=5)
        
        ttk.Button(preview_frame, text="🔄 Update Preview", command=self.update_cover_preview).pack(fill=tk.X, pady=5)
        
        ttk.Separator(preview_frame, orient=tk.HORIZONTAL).pack(fill=tk.X, pady=10)
        
        ttk.Button(preview_frame, text="📕 Generate Cover PDF", command=self.generate_cover_pdf, style='Generate.TButton').pack(fill=tk.X, pady=5)
        
    def create_ai_tab(self):
        # AI tab layout
        container = ttk.PanedWindow(self.ai_frame, orient=tk.HORIZONTAL)
        container.pack(fill=tk.BOTH, expand=True)
        
        # Left side - Controls
        controls = ttk.LabelFrame(container, text="⚙️ AI Settings", padding=15)
        container.add(controls, weight=1)
        
        ttk.Label(controls, text="Gemini API Key:", style='Header.TLabel').pack(anchor=tk.W)
        ttk.Entry(controls, textvariable=self.ai_api_key, show="*", width=40).pack(fill=tk.X, pady=(5, 15))
        
        ttk.Label(controls, text="What is this book about? (Your Prompt):", style='Header.TLabel').pack(anchor=tk.W)
        self.ai_prompt_text = tk.Text(controls, height=6, font=('Segoe UI', 10), wrap=tk.WORD)
        self.ai_prompt_text.pack(fill=tk.X, pady=(5, 15))
        
        row1 = ttk.Frame(controls)
        row1.pack(fill=tk.X, pady=5)
        
        ttk.Label(row1, text="Book Type:", style='Header.TLabel').pack(side=tk.LEFT)
        ttk.Combobox(row1, textvariable=self.ai_book_type, values=["Story Book", "Bedtime Story", "Text/Novel", "Anime", "Coloring Book Theme"], state='readonly', width=20).pack(side=tk.LEFT, padx=10)
        
        row2 = ttk.Frame(controls)
        row2.pack(fill=tk.X, pady=5)
        
        ttk.Label(row2, text="Page Count:", style='Header.TLabel').pack(side=tk.LEFT)
        ttk.Spinbox(row2, from_=24, to=200, textvariable=self.ai_page_count, width=10).pack(side=tk.LEFT, padx=10)
        
        ttk.Separator(controls, orient=tk.HORIZONTAL).pack(fill=tk.X, pady=15)
        
        ttk.Button(controls, text="🚀 START AI GENERATION", command=self.start_ai_generation, style='Generate.TButton').pack(fill=tk.X, pady=10)
        
        # Right side - Results
        results = ttk.LabelFrame(container, text="📝 Generated KDP Details", padding=15)
        container.add(results, weight=2)
        
        ttk.Label(results, text="Book Title:", style='Header.TLabel').pack(anchor=tk.W)
        self.ai_title_out = ttk.Entry(results, font=('Segoe UI', 11, 'bold'))
        self.ai_title_out.pack(fill=tk.X, pady=(5, 10))
        
        ttk.Label(results, text="Description:", style='Header.TLabel').pack(anchor=tk.W)
        self.ai_desc_out = tk.Text(results, height=10, font=('Segoe UI', 10), wrap=tk.WORD)
        self.ai_desc_out.pack(fill=tk.X, pady=(5, 10))
        
        ttk.Label(results, text="Keywords & Tags:", style='Header.TLabel').pack(anchor=tk.W)
        self.ai_tags_out = ttk.Entry(results)
        self.ai_tags_out.pack(fill=tk.X, pady=(5, 10))
        
        ttk.Button(results, text="📋 Copy All Details", command=self.copy_ai_details).pack(anchor=tk.E)

    def start_ai_generation(self):
        key = self.ai_api_key.get()
        prompt = self.ai_prompt_text.get("1.0", tk.END).strip()
        
        if not key:
            messagebox.showwarning("API Key Missing", "Please enter your Gemini API Key.")
            return
        if not prompt:
            messagebox.showwarning("Prompt Missing", "Tell the AI what the book is about!")
            return
            
        self.ai_agent = AIBookAgent(key)
        self.status_label.config(text="AI is thinking...")
        self.progress_var.set(10)
        
        threading.Thread(target=self._ai_generation_thread, args=(prompt, self.ai_book_type.get(), self.ai_page_count.get())).start()

    def _ai_generation_thread(self, prompt, btype, pages):
        try:
            # 1. Listing Details
            self.root.after(0, lambda: self.status_label.config(text="Generating KDP listing details..."))
            details = self.ai_agent.generate_listing_details(prompt, btype)
            self.root.after(0, lambda: self._update_ai_details(details))
            self.progress_var.set(30)
            
            # 2. Content (Story/Text)
            self.root.after(0, lambda: self.status_label.config(text="Writing the story..."))
            story_pages = self.ai_agent.generate_story_content(prompt, btype, pages)
            self.progress_var.set(50)
            
            # 3. Images (Anime or Illustrated Story)
            image_paths = []
            if btype in ["Anime", "Coloring Book Theme", "Story Book", "Bedtime Story"]:
                self.root.after(0, lambda: self.status_label.config(text="Generating illustrations..."))
                img_prompts = self.ai_agent.generate_image_prompts(prompt, btype, pages)
                
                temp_dir = os.path.join(tempfile.gettempdir(), f"kdp_ai_{int(time.time())}")
                os.makedirs(temp_dir, exist_ok=True)
                
                for i, p in enumerate(img_prompts):
                    self.root.after(0, lambda i=i: self.status_label.config(text=f"Downloading image {i+1}/{pages}..."))
                    img_path = os.path.join(temp_dir, f"page_{i}.png")
                    if self.ai_agent.download_image(p, img_path, seed=i*10):
                        image_paths.append(img_path)
                    self.progress_var.set(50 + (i/pages * 40))

            # 4. Final PDF Assembly
            self.root.after(0, lambda: self.status_label.config(text="Assembling final PDF..."))
            size_name = self.selected_size.get()
            w_in, h_in = get_size_dimensions(size_name)
            
            output_pdf = os.path.join(os.path.expanduser("~"), "Desktop", f"AI_Generated_Book_{int(time.time())}.pdf")
            
            success, msg = self.generator.generate_ai_book(
                output_pdf, w_in, h_in, btype, story_pages, image_paths, 
                progress_callback=lambda c, t, s: self.root.after(0, lambda: self.status_label.config(text=s))
            )
            
            if success:
                self.root.after(0, lambda: self.progress_var.set(100))
                self.root.after(0, lambda: messagebox.showinfo("Success!", f"Book fully generated and saved to Desktop!\n\n{msg}"))
                self.root.after(0, lambda: os.startfile(output_pdf))
            else:
                self.root.after(0, lambda: messagebox.showerror("PDF Error", msg))
                
        except Exception as e:
            self.root.after(0, lambda: messagebox.showerror("AI Error", str(e)))
            self.root.after(0, lambda: self.status_label.config(text="Error occurred"))

    def _update_ai_details(self, details):
        self.ai_title_out.delete(0, tk.END)
        self.ai_title_out.insert(0, details.get('title', ''))
        
        self.ai_desc_out.delete("1.0", tk.END)
        self.ai_desc_out.insert("1.0", details.get('description', ''))
        
        tags = ", ".join(details.get('keywords', []))
        self.ai_tags_out.delete(0, tk.END)
        self.ai_tags_out.insert(0, tags)

    def copy_ai_details(self):
        title = self.ai_title_out.get()
        desc = self.ai_desc_out.get("1.0", tk.END)
        tags = self.ai_tags_out.get()
        all_text = f"TITLE: {title}\n\nDESCRIPTION:\n{desc}\n\nKEYWORDS: {tags}"
        self.root.clipboard_clear()
        self.root.clipboard_append(all_text)
        messagebox.showinfo("Copied", "KDP details copied to clipboard!")
        bottom = ttk.Frame(parent)
        bottom.pack(fill=tk.X, pady=(10, 0))
        
        self.progress_var = tk.DoubleVar(value=0)
        self.progress_bar = ttk.Progressbar(bottom, variable=self.progress_var, maximum=100)
        self.progress_bar.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 10))
        
        self.status_label = ttk.Label(bottom, text="Ready", style='Info.TLabel')
        self.status_label.pack(side=tk.LEFT)
        
    # === Interior Methods ===
    
    def add_empty_placeholder(self):
        idx = len(self.placeholders)
        callbacks = {
            'on_added': self.on_image_added,
            'on_removed': self.on_image_removed,
            'on_selected': self.on_image_selected
        }
        
        placeholder = ImagePlaceholder(self.placeholder_inner, idx, callbacks, size=(130, 160))
        row, col = idx // 5, idx % 5
        placeholder.grid(row=row, column=col, padx=6, pady=6)
        self.placeholders.append(placeholder)
        
    def on_image_added(self, index, image_path):
        while len(self.image_paths) <= index:
            self.image_paths.append(None)
        self.image_paths[index] = image_path
        
        while self.image_paths and self.image_paths[-1] is None:
            self.image_paths.pop()
            
        if index == len(self.placeholders) - 1:
            self.add_empty_placeholder()
            
        self.update_counts()
        self.on_image_selected(index)
        
    def on_image_removed(self, index):
        if index < len(self.image_paths):
            self.image_paths[index] = None
        self.placeholders[index].clear_image()
        self.update_counts()
        
    def on_image_selected(self, index):
        for i, ph in enumerate(self.placeholders):
            ph.set_selected(i == index)
        self.selected_index.set(index)
        
        if index < len(self.image_paths) and self.image_paths[index]:
            self.update_mini_preview(self.image_paths[index])
        else:
            self.mini_canvas.delete('all')
            
    def update_counts(self):
        valid = [p for p in self.image_paths if p]
        total = len(valid)
        pages = total * 2 if self.insert_blanks.get() else total
        self.count_label.config(text=f"{total} images • {pages} pages")
        
    def update_size_info(self):
        size_name = self.selected_size.get()
        w, h = get_size_dimensions(size_name)
        self.size_info.config(text=f"Page: {w}\" × {h}\"")
        
        border = self.border_size.get()
        interior_w, interior_h = w - border, h - border
        if interior_w > 0 and interior_h > 0:
            self.interior_info.config(text=f"Interior: {interior_w:.2f}\" × {interior_h:.2f}\"", foreground='#27ae60')
        else:
            self.interior_info.config(text="⚠️ Border too large!", foreground='#e74c3c')
            
    def on_settings_changed(self, event=None):
        self.update_size_info()
        self.update_cover_dimensions()
        
    def update_mini_preview(self, image_path):
        try:
            size_name = self.selected_size.get()
            w, h = get_size_dimensions(size_name)
            border = self.border_size.get()
            
            preview = self.processor.create_preview(image_path, w, h, border, preview_size=(160, 180))
            self.mini_photo = ImageTk.PhotoImage(preview)
            
            self.mini_canvas.delete('all')
            self.mini_canvas.create_image(90, 100, image=self.mini_photo)
        except:
            pass
            
    def import_images(self):
        files = filedialog.askopenfilenames(
            title="Select Images",
            filetypes=[("Image files", "*.png *.jpg *.jpeg *.bmp *.tiff *.gif")]
        )
        self._add_images(files)
        
    def import_folder(self):
        folder = filedialog.askdirectory(title="Select Folder")
        if folder:
            extensions = ('.png', '.jpg', '.jpeg', '.bmp', '.tiff', '.gif')
            files = sorted([os.path.join(folder, f) for f in os.listdir(folder) if f.lower().endswith(extensions)])
            self._add_images(files)
            
    def _add_images(self, files):
        if not files:
            return
        count = 0
        for file_path in files:
            is_valid, _ = validate_image(file_path)
            if is_valid:
                idx = len([p for p in self.image_paths if p])
                while len(self.placeholders) <= idx:
                    self.add_empty_placeholder()
                self.placeholders[idx].set_image(file_path)
                self.on_image_added(idx, file_path)
                count += 1
        self.status_label.config(text=f"Added {count} images")
        
    def remove_selected(self):
        idx = self.selected_index.get()
        if idx >= 0 and idx < len(self.placeholders):
            self.on_image_removed(idx)
            
    def clear_all(self):
        if self.image_paths and messagebox.askyesno("Confirm", "Remove all images?"):
            self.image_paths.clear()
            for ph in self.placeholders:
                ph.destroy()
            self.placeholders.clear()
            self.add_empty_placeholder()
            self.update_counts()
            
    def rotate_selected(self, degrees):
        idx = self.selected_index.get()
        if idx >= 0 and idx < len(self.image_paths) and self.image_paths[idx]:
            current = self.image_rotations.get(idx, 0)
            new_rotation = (current + degrees) % 360
            self.image_rotations[idx] = new_rotation
            self.placeholders[idx].set_image(self.image_paths[idx], new_rotation)
            
    def move_up(self):
        idx = self.selected_index.get()
        if idx > 0 and idx < len(self.image_paths) and self.image_paths[idx]:
            self.image_paths[idx], self.image_paths[idx-1] = self.image_paths[idx-1], self.image_paths[idx]
            self._refresh_placeholders()
            self.on_image_selected(idx - 1)
            
    def move_down(self):
        idx = self.selected_index.get()
        if idx >= 0 and idx < len(self.image_paths) - 1 and self.image_paths[idx]:
            self.image_paths[idx], self.image_paths[idx+1] = self.image_paths[idx+1], self.image_paths[idx]
            self._refresh_placeholders()
            self.on_image_selected(idx + 1)
            
    def _refresh_placeholders(self):
        for i, ph in enumerate(self.placeholders):
            if i < len(self.image_paths) and self.image_paths[i]:
                ph.set_image(self.image_paths[i], self.image_rotations.get(i, 0))
            else:
                ph.clear_image()
                
    def generate_interior_pdf(self):
        valid_paths = [p for p in self.image_paths if p]
        if not valid_paths:
            messagebox.showwarning("No Images", "Add some images first!")
            return
            
        output_path = filedialog.asksaveasfilename(
            title="Save Interior PDF",
            defaultextension=".pdf",
            filetypes=[("PDF files", "*.pdf")],
            initialfile="kdp_interior.pdf"
        )
        
        if output_path:
            self.status_label.config(text="Generating...")
            threading.Thread(target=self._generate_interior_thread, args=(output_path, valid_paths)).start()
            
    def _generate_interior_thread(self, output_path, image_paths):
        try:
            size_name = self.selected_size.get()
            w, h = get_size_dimensions(size_name)
            border = self.border_size.get()
            insert_blanks = self.insert_blanks.get()
            
            def progress(cur, total, status):
                self.root.after(0, lambda: self.progress_var.set((cur/total)*100))
                self.root.after(0, lambda: self.status_label.config(text=status))
                
            success, msg = self.generator.generate_book_from_images(
                output_path, image_paths, w, h, border, insert_blanks, progress
            )
            
            if success:
                self.root.after(0, lambda: self._on_generate_complete(output_path, msg))
            else:
                self.root.after(0, lambda: messagebox.showerror("Error", msg))
        except Exception as e:
            self.root.after(0, lambda: messagebox.showerror("Error", str(e)))
            
    def _on_generate_complete(self, path, msg):
        self.progress_var.set(100)
        self.status_label.config(text="Complete!")
        if messagebox.askyesno("Success!", f"{msg}\n\nOpen PDF?"):
            os.startfile(path)
            
    # === Cover Methods ===
    
    def update_cover_dimensions(self):
        size_name = self.selected_size.get()
        w, h = get_size_dimensions(size_name)
        page_count = self.page_count.get()
        paper = self.paper_type.get()
        
        calc = KDPCoverCalculator(w, h, page_count, paper, has_bleed=True)
        dims = calc.calculate_cover_dimensions()
        
        self.cover_dims_label.config(text=f"Full: {dims['full_width']:.3f}\" × {dims['full_height']:.3f}\"")
        self.spine_width_label.config(text=f"Spine: {dims['spine_width']:.3f}\" ({dims['spine_width_px']}px)")
        
    def auto_page_count(self):
        valid = [p for p in self.image_paths if p]
        count = len(valid)
        if self.insert_blanks.get():
            count *= 2
        if count < 24:
            count = 24
        self.page_count.set(count)
        self.update_cover_dimensions()
        
    def select_cover_image(self, side):
        file_path = filedialog.askopenfilename(
            title=f"Select {side.title()} Cover",
            filetypes=[("Image files", "*.png *.jpg *.jpeg")]
        )
        
        if file_path:
            if side == 'front':
                self.cover_front_path.set(file_path)
                self._update_cover_preview_image(self.front_preview, file_path)
            else:
                self.cover_back_path.set(file_path)
                self._update_cover_preview_image(self.back_preview, file_path)
                
    def _update_cover_preview_image(self, canvas, image_path):
        try:
            img = Image.open(image_path)
            img.thumbnail((180, 230), Image.Resampling.LANCZOS)
            photo = ImageTk.PhotoImage(img)
            
            canvas.delete('all')
            canvas.create_image(100, 125, image=photo)
            canvas.photo = photo
        except:
            pass
            
    def choose_spine_color(self, event=None):
        color = colorchooser.askcolor(initialcolor=self.spine_color.get())[1]
        if color:
            self.spine_color.set(color)
            self.spine_color_preview.config(bg=color)
            
    def choose_text_color(self, event=None):
        color = colorchooser.askcolor(initialcolor=self.spine_text_color.get())[1]
        if color:
            self.spine_text_color.set(color)
            self.text_color_preview.config(bg=color)
            
    def update_cover_preview(self):
        front = self.cover_front_path.get()
        back = self.cover_back_path.get()
        
        if not front and not back:
            return
            
        try:
            size_name = self.selected_size.get()
            w, h = get_size_dimensions(size_name)
            calc = KDPCoverCalculator(w, h, self.page_count.get(), self.paper_type.get())
            
            preview = self.cover_generator.create_cover_preview(
                calc, front if front else None, back if back else None,
                self.spine_color.get(), preview_size=(340, 240)
            )
            
            self.cover_photo = ImageTk.PhotoImage(preview)
            self.cover_preview_canvas.delete('all')
            self.cover_preview_canvas.create_image(175, 125, image=self.cover_photo)
        except Exception as e:
            print(f"Preview error: {e}")
            
    def generate_cover_pdf(self):
        front = self.cover_front_path.get()
        back = self.cover_back_path.get()
        
        if not front or not back:
            messagebox.showwarning("Missing Images", "Please select both front and back cover images!")
            return
            
        output_path = filedialog.asksaveasfilename(
            title="Save Cover PDF",
            defaultextension=".pdf",
            filetypes=[("PDF files", "*.pdf")],
            initialfile="kdp_cover.pdf"
        )
        
        if output_path:
            self.status_label.config(text="Generating cover...")
            threading.Thread(target=self._generate_cover_thread, args=(output_path,)).start()
            
    def _generate_cover_thread(self, output_path):
        try:
            size_name = self.selected_size.get()
            w, h = get_size_dimensions(size_name)
            calc = KDPCoverCalculator(w, h, self.page_count.get(), self.paper_type.get())
            
            def progress(p, status):
                self.root.after(0, lambda: self.progress_var.set(p))
                self.root.after(0, lambda: self.status_label.config(text=status))
                
            success, msg = self.cover_generator.generate_cover_pdf(
                calc,
                self.cover_front_path.get(),
                self.cover_back_path.get(),
                self.spine_color.get(),
                self.spine_text.get(),
                self.spine_text_color.get(),
                output_path,
                progress
            )
            
            if success:
                self.root.after(0, lambda: self._on_generate_complete(output_path, msg))
            else:
                self.root.after(0, lambda: messagebox.showerror("Error", msg))
        except Exception as e:
            self.root.after(0, lambda: messagebox.showerror("Error", str(e)))
            
    # === Project Methods ===
    
    def save_project(self):
        path = filedialog.asksaveasfilename(
            title="Save Project",
            defaultextension=".kdp",
            filetypes=[("KDP Project", "*.kdp")]
        )
        
        if path:
            project = {
                'version': '1.0',
                'created': datetime.now().isoformat(),
                'interior': {
                    'size': self.selected_size.get(),
                    'border': self.border_size.get(),
                    'blanks': self.insert_blanks.get(),
                    'page_numbers': self.add_page_numbers.get(),
                    'bleed': self.include_bleed.get(),
                    'images': [p for p in self.image_paths if p],
                    'rotations': self.image_rotations
                },
                'cover': {
                    'front': self.cover_front_path.get(),
                    'back': self.cover_back_path.get(),
                    'spine_color': self.spine_color.get(),
                    'spine_text': self.spine_text.get(),
                    'text_color': self.spine_text_color.get(),
                    'paper_type': self.paper_type.get(),
                    'page_count': self.page_count.get()
                }
            }
            
            with open(path, 'w') as f:
                json.dump(project, f, indent=2)
            self.status_label.config(text="Project saved!")
            
    def load_project(self):
        path = filedialog.askopenfilename(
            title="Load Project",
            filetypes=[("KDP Project", "*.kdp")]
        )
        
        if path:
            with open(path, 'r') as f:
                project = json.load(f)
                
            # Load interior
            interior = project.get('interior', {})
            self.selected_size.set(interior.get('size', '8.5 x 8.5 in'))
            self.border_size.set(interior.get('border', 2.0))
            self.insert_blanks.set(interior.get('blanks', True))
            self.add_page_numbers.set(interior.get('page_numbers', False))
            self.include_bleed.set(interior.get('bleed', False))
            
            # Clear and reload images
            self.clear_all()
            images = interior.get('images', [])
            self._add_images(images)
            self.image_rotations = {int(k): v for k, v in interior.get('rotations', {}).items()}
            
            # Load cover
            cover = project.get('cover', {})
            self.cover_front_path.set(cover.get('front', ''))
            self.cover_back_path.set(cover.get('back', ''))
            self.spine_color.set(cover.get('spine_color', '#2C3E50'))
            self.spine_text.set(cover.get('spine_text', ''))
            self.spine_text_color.set(cover.get('text_color', '#FFFFFF'))
            self.paper_type.set(cover.get('paper_type', 'White Paper'))
            self.page_count.set(cover.get('page_count', 50))
            
            self.update_size_info()
            self.update_cover_dimensions()
            self.status_label.config(text="Project loaded!")
            
    # === Window Methods ===
    
    def close_app(self):
        if self.image_paths and any(p for p in self.image_paths):
            if not messagebox.askyesno("Confirm", "You have unsaved work. Exit anyway?"):
                return
        self.root.quit()
        self.root.destroy()
        
    def toggle_maximize(self):
        if self.root.state() == 'zoomed':
            self.root.state('normal')
        else:
            self.root.state('zoomed')


def main():
    root = tk.Tk()
    root.update_idletasks()
    
    w, h = 1400, 900
    x = (root.winfo_screenwidth() - w) // 2
    y = (root.winfo_screenheight() - h) // 2
    root.geometry(f"{w}x{h}+{x}+{y}")
    
    app = KDPBookCreator(root)
    root.mainloop()


if __name__ == "__main__":
    main()
