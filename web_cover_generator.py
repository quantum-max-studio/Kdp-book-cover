"""
Web Cover Generator for Amazon KDP Book Cover Creator
Handles image processing, composition, and PDF generation for the web application
"""

from PIL import Image, ImageDraw, ImageFont
from reportlab.lib.pagesizes import inch
from reportlab.pdfgen import canvas
from reportlab.lib.utils import ImageReader
import io
import os
import base64
from cover_calculator import KDPCoverCalculator, PAPER_TYPES, BLEED_SIZE


class WebCoverGenerator:
    """Generate Amazon KDP book covers for web application"""
    
    def __init__(self, dpi=300):
        self.dpi = dpi
        self.template_image = None
        self.front_image = None
        self.back_image = None
        self.template_dimensions = None
    
    def inches_to_pixels(self, inches):
        """Convert inches to pixels at current DPI"""
        return int(inches * self.dpi)
    
    def pixels_to_inches(self, pixels):
        """Convert pixels to inches at current DPI"""
        return pixels / self.dpi
    
    def hex_to_rgb(self, hex_color):
        """Convert hex color to RGB tuple"""
        hex_color = hex_color.lstrip('#')
        return tuple(int(hex_color[i:i+2], 16) for i in (0, 2, 4))
    
    def load_image_from_bytes(self, image_bytes):
        """Load PIL Image from bytes"""
        return Image.open(io.BytesIO(image_bytes))
    
    def detect_template_dimensions(self, image_bytes):
        """
        Detect dimensions from uploaded template image
        
        Returns:
            dict with width, height in pixels and inches
        """
        img = self.load_image_from_bytes(image_bytes)
        self.template_image = img
        
        width_px, height_px = img.size
        width_in = self.pixels_to_inches(width_px)
        height_in = self.pixels_to_inches(height_px)
        
        self.template_dimensions = {
            'width_px': width_px,
            'height_px': height_px,
            'width_in': round(width_in, 3),
            'height_in': round(height_in, 3),
            'format': img.format or 'Unknown',
            'mode': img.mode
        }
        
        return self.template_dimensions
    
    def set_front_image(self, image_bytes):
        """Set front cover image from bytes"""
        self.front_image = self.load_image_from_bytes(image_bytes)
        return {
            'width': self.front_image.width,
            'height': self.front_image.height
        }
    
    def set_back_image(self, image_bytes):
        """Set back cover image from bytes"""
        self.back_image = self.load_image_from_bytes(image_bytes)
        return {
            'width': self.back_image.width,
            'height': self.back_image.height
        }
    
    def calculate_layout_from_template(self, page_width, page_height, page_count, paper_type="White Paper"):
        """
        Calculate cover layout based on template dimensions or manual input
        
        Returns:
            dict with layout information
        """
        calculator = KDPCoverCalculator(
            page_width=page_width,
            page_height=page_height,
            page_count=page_count,
            paper_type=paper_type,
            has_bleed=True
        )
        
        dims = calculator.calculate_cover_dimensions()
        
        return {
            'full_width_in': dims['full_width'],
            'full_height_in': dims['full_height'],
            'full_width_px': dims['full_width_px'],
            'full_height_px': dims['full_height_px'],
            'spine_width_in': dims['spine_width'],
            'spine_width_px': dims['spine_width_px'],
            'spine_start_px': self.inches_to_pixels(dims['spine_start_x']),
            'back_width_px': self.inches_to_pixels(page_width + BLEED_SIZE),
            'front_width_px': self.inches_to_pixels(page_width + BLEED_SIZE),
            'bleed_px': self.inches_to_pixels(BLEED_SIZE),
            'can_have_spine_text': dims['can_have_spine_text'],
            'calculator': calculator
        }
    
    def _resize_image_to_fill(self, img, target_width, target_height):
        """Resize image to fill target dimensions (crop if needed)"""
        if img.mode != 'RGB':
            if img.mode == 'RGBA' or img.mode == 'P':
                background = Image.new('RGB', img.size, 'white')
                if img.mode == 'P':
                    img = img.convert('RGBA')
                if img.mode == 'RGBA':
                    background.paste(img, mask=img.split()[-1])
                img = background
            else:
                img = img.convert('RGB')
        
        # Calculate scale to fill (cover) the target area
        img_ratio = img.width / img.height
        target_ratio = target_width / target_height
        
        if img_ratio > target_ratio:
            # Image is wider - scale by height and crop width
            new_height = target_height
            new_width = int(img.width * (target_height / img.height))
        else:
            # Image is taller - scale by width and crop height
            new_width = target_width
            new_height = int(img.height * (target_width / img.width))
        
        # Resize with high quality
        resized = img.resize((new_width, new_height), Image.Resampling.LANCZOS)
        
        # Crop to exact target size (center crop)
        left = (new_width - target_width) // 2
        top = (new_height - target_height) // 2
        right = left + target_width
        bottom = top + target_height
        
        return resized.crop((left, top, right, bottom))
    
    def generate_cover(self, layout, spine_color="#FFFFFF", spine_text="", spine_text_color="#000000"):
        """
        Generate complete book cover
        
        Args:
            layout: Layout dictionary from calculate_layout_from_template
            spine_color: Hex color for spine background
            spine_text: Optional text for spine
            spine_text_color: Hex color for spine text
            
        Returns:
            PIL Image of complete cover
        """
        full_width = layout['full_width_px']
        full_height = layout['full_height_px']
        spine_width = layout['spine_width_px']
        spine_start = layout['spine_start_px']
        back_width = layout['back_width_px']
        front_width = layout['front_width_px']
        
        # Create white canvas
        cover = Image.new('RGB', (full_width, full_height), 'white')
        draw = ImageDraw.Draw(cover)
        
        # Draw spine background
        spine_rgb = self.hex_to_rgb(spine_color)
        draw.rectangle(
            [spine_start, 0, spine_start + spine_width, full_height],
            fill=spine_rgb
        )
        
        # Place back cover (left side)
        if self.back_image:
            back_resized = self._resize_image_to_fill(
                self.back_image.copy(), 
                back_width, 
                full_height
            )
            cover.paste(back_resized, (0, 0))
        
        # Place front cover (right side)
        if self.front_image:
            front_start_x = spine_start + spine_width
            front_resized = self._resize_image_to_fill(
                self.front_image.copy(), 
                front_width, 
                full_height
            )
            cover.paste(front_resized, (front_start_x, 0))
        
        # Draw spine text if provided and spine is wide enough
        if spine_text and layout['can_have_spine_text']:
            self._draw_spine_text(
                cover, spine_text, spine_text_color, 
                spine_start, spine_width, full_height
            )
        
        return cover
    
    def _draw_spine_text(self, cover, text, color, spine_start, spine_width, height):
        """Draw rotated text on spine"""
        text_color = self.hex_to_rgb(color)
        
        # Calculate font size based on spine width
        font_size = int(spine_width * 0.6)
        font_size = max(12, min(font_size, 72))  # Clamp between 12 and 72
        
        try:
            # Try to load a nice font
            font_paths = [
                "C:/Windows/Fonts/arial.ttf",
                "C:/Windows/Fonts/calibri.ttf",
                "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
                "/System/Library/Fonts/Helvetica.ttc"
            ]
            font = None
            for path in font_paths:
                if os.path.exists(path):
                    font = ImageFont.truetype(path, font_size)
                    break
            if font is None:
                font = ImageFont.load_default()
        except:
            font = ImageFont.load_default()
        
        # Create text image
        dummy_draw = ImageDraw.Draw(Image.new('RGB', (1, 1)))
        bbox = dummy_draw.textbbox((0, 0), text, font=font)
        text_width = bbox[2] - bbox[0]
        text_height = bbox[3] - bbox[1]
        
        # Create text image with padding
        text_img = Image.new('RGBA', (text_width + 20, text_height + 20), (0, 0, 0, 0))
        text_draw = ImageDraw.Draw(text_img)
        text_draw.text((10, 10), text, font=font, fill=text_color + (255,))
        
        # Rotate 90 degrees (spine text reads bottom to top)
        rotated = text_img.rotate(90, expand=True)
        
        # Calculate position (centered on spine)
        x = spine_start + (spine_width - rotated.width) // 2
        y = (height - rotated.height) // 2
        
        # Paste rotated text
        cover.paste(rotated, (x, y), rotated)
    
    def generate_preview(self, layout, spine_color="#FFFFFF", spine_text="", 
                         spine_text_color="#000000", max_width=800):
        """
        Generate a preview image for web display
        
        Returns:
            Base64 encoded PNG image
        """
        cover = self.generate_cover(layout, spine_color, spine_text, spine_text_color)
        
        # Calculate preview size maintaining aspect ratio
        aspect = cover.height / cover.width
        preview_width = min(max_width, cover.width)
        preview_height = int(preview_width * aspect)
        
        # Resize for preview
        preview = cover.resize((preview_width, preview_height), Image.Resampling.LANCZOS)
        
        # Convert to base64
        buffer = io.BytesIO()
        preview.save(buffer, format='PNG', optimize=True)
        buffer.seek(0)
        
        return base64.b64encode(buffer.getvalue()).decode('utf-8')
    
    def generate_pdf(self, layout, spine_color="#FFFFFF", spine_text="", 
                     spine_text_color="#000000", output_path=None):
        """
        Generate high-quality PDF at 300 DPI
        
        Args:
            layout: Layout dictionary
            spine_color: Hex color for spine
            spine_text: Optional spine text
            spine_text_color: Hex color for spine text
            output_path: Optional file path (if None, returns bytes)
            
        Returns:
            If output_path: tuple (success, message)
            If no output_path: bytes of PDF
        """
        # Generate full-resolution cover
        cover = self.generate_cover(layout, spine_color, spine_text, spine_text_color)
        
        # Page size in points (72 points per inch)
        page_width_pt = layout['full_width_in'] * 72
        page_height_pt = layout['full_height_in'] * 72
        
        # Create PDF
        if output_path:
            pdf_buffer = output_path
        else:
            pdf_buffer = io.BytesIO()
        
        c = canvas.Canvas(pdf_buffer, pagesize=(page_width_pt, page_height_pt))
        
        # Set PDF metadata
        c.setTitle("KDP Book Cover")
        c.setAuthor("KDP Book Cover Creator")
        c.setCreator(f"KDP Book Cover Creator - {self.dpi} DPI")
        
        # Save cover image to buffer at full resolution
        img_buffer = io.BytesIO()
        cover.save(img_buffer, format='PNG', dpi=(self.dpi, self.dpi))
        img_buffer.seek(0)
        
        # Draw image on PDF
        img_reader = ImageReader(img_buffer)
        c.drawImage(
            img_reader,
            0, 0,
            width=page_width_pt,
            height=page_height_pt,
            preserveAspectRatio=False
        )
        
        c.save()
        
        if output_path:
            return True, f"PDF saved to {output_path}"
        else:
            pdf_buffer.seek(0)
            return pdf_buffer.getvalue()
    
    def get_status(self):
        """Get current status of uploaded images"""
        return {
            'template_loaded': self.template_image is not None,
            'template_dimensions': self.template_dimensions,
            'front_loaded': self.front_image is not None,
            'front_size': {
                'width': self.front_image.width,
                'height': self.front_image.height
            } if self.front_image else None,
            'back_loaded': self.back_image is not None,
            'back_size': {
                'width': self.back_image.width,
                'height': self.back_image.height
            } if self.back_image else None
        }
    
    def clear(self):
        """Clear all loaded images"""
        self.template_image = None
        self.front_image = None
        self.back_image = None
        self.template_dimensions = None


def get_paper_types():
    """Return list of available paper types"""
    return list(PAPER_TYPES.keys())
