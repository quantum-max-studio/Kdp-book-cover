"""
Amazon KDP Cover Generator
Creates full print-ready book covers with front, spine, and back
"""

from PIL import Image, ImageDraw, ImageFont
import os
from cover_calculator import KDPCoverCalculator, get_paper_types


class CoverGenerator:
    """Generate Amazon KDP book covers with proper dimensions"""
    
    def __init__(self, dpi=300):
        self.dpi = dpi
        
    def inches_to_pixels(self, inches):
        """Convert inches to pixels at current DPI"""
        return int(inches * self.dpi)
    
    def hex_to_rgb(self, hex_color):
        """Convert hex color to RGB tuple"""
        hex_color = hex_color.lstrip('#')
        return tuple(int(hex_color[i:i+2], 16) for i in (0, 2, 4))
    
    def generate_cover(self, calculator, front_image_path, back_image_path, 
                       spine_color="#FFFFFF", spine_text="", spine_text_color="#000000",
                       output_path=None, progress_callback=None):
        """
        Generate a complete book cover
        
        Args:
            calculator: KDPCoverCalculator instance
            front_image_path: Path to front cover image
            back_image_path: Path to back cover image
            spine_color: Hex color for spine (e.g., "#FF0000")
            spine_text: Optional text for spine
            spine_text_color: Hex color for spine text
            output_path: Optional path to save the cover
            progress_callback: Optional callback(progress, status)
            
        Returns:
            PIL Image of the complete cover
        """
        dims = calculator.calculate_cover_dimensions()
        
        if progress_callback:
            progress_callback(10, "Calculating dimensions...")
        
        # Create full cover canvas
        full_width_px = dims['full_width_px']
        full_height_px = dims['full_height_px']
        
        # Convert spine color
        spine_rgb = self.hex_to_rgb(spine_color)
        
        # Create white canvas (will be covered by images)
        cover = Image.new('RGB', (full_width_px, full_height_px), 'white')
        draw = ImageDraw.Draw(cover)
        
        if progress_callback:
            progress_callback(20, "Processing back cover...")
        
        # Calculate positions in pixels
        bleed_px = self.inches_to_pixels(dims['bleed'])
        spine_start_px = self.inches_to_pixels(dims['spine_start_x'])
        spine_width_px = dims['spine_width_px']
        
        # Load and place back cover (left side)
        if back_image_path and os.path.exists(back_image_path):
            back_img = self._load_and_resize_image(
                back_image_path,
                spine_start_px,  # Back goes from 0 to spine start
                full_height_px
            )
            cover.paste(back_img, (0, 0))
        
        if progress_callback:
            progress_callback(40, "Processing front cover...")
        
        # Load and place front cover (right side)
        if front_image_path and os.path.exists(front_image_path):
            front_width_px = full_width_px - spine_start_px - spine_width_px
            front_img = self._load_and_resize_image(
                front_image_path,
                front_width_px,
                full_height_px
            )
            front_x = spine_start_px + spine_width_px
            cover.paste(front_img, (front_x, 0))
        
        if progress_callback:
            progress_callback(60, "Drawing spine...")
        
        # Draw spine (center area)
        spine_end_px = spine_start_px + spine_width_px
        draw.rectangle(
            [spine_start_px, 0, spine_end_px, full_height_px],
            fill=spine_rgb
        )
        
        if progress_callback:
            progress_callback(70, "Adding spine text...")
        
        # Add spine text if provided and spine is wide enough
        if spine_text and dims['can_have_spine_text']:
            self._draw_spine_text(
                draw, spine_text, spine_text_color,
                spine_start_px, spine_width_px, full_height_px
            )
        
        if progress_callback:
            progress_callback(85, "Drawing guide lines...")
        
        # Draw trim/bleed lines (optional - can be toggled)
        # These help visualize where the book will be cut
        
        if progress_callback:
            progress_callback(95, "Saving cover...")
        
        # Save if path provided
        if output_path:
            # Save at high quality
            cover.save(output_path, 'PDF', resolution=self.dpi, quality=100)
            
        if progress_callback:
            progress_callback(100, "Complete!")
            
        return cover
    
    def _load_and_resize_image(self, image_path, target_width, target_height):
        """Load and resize an image to fill the target dimensions"""
        img = Image.open(image_path)
        
        # Convert to RGB if necessary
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
        
        # Resize to fill (may crop)
        img_ratio = img.width / img.height
        target_ratio = target_width / target_height
        
        if img_ratio > target_ratio:
            # Image is wider, scale by height
            new_height = target_height
            new_width = int(target_height * img_ratio)
        else:
            # Image is taller, scale by width
            new_width = target_width
            new_height = int(target_width / img_ratio)
        
        img = img.resize((new_width, new_height), Image.Resampling.LANCZOS)
        
        # Center crop to exact dimensions
        left = (new_width - target_width) // 2
        top = (new_height - target_height) // 2
        right = left + target_width
        bottom = top + target_height
        
        img = img.crop((left, top, right, bottom))
        
        return img
    
    def _draw_spine_text(self, draw, text, color, spine_start_px, spine_width_px, height_px):
        """Draw rotated text on the spine"""
        text_color = self.hex_to_rgb(color)
        
        # Calculate font size based on spine width (90% of spine width max)
        max_font_size = int(spine_width_px * 0.7)
        
        # Try to load a nice font, fall back to default
        font = None
        font_size = min(max_font_size, 60)
        
        try:
            # Try common fonts
            for font_name in ['arial.ttf', 'segoeui.ttf', 'calibri.ttf', 'verdana.ttf']:
                try:
                    font = ImageFont.truetype(font_name, font_size)
                    break
                except:
                    continue
        except:
            pass
        
        if font is None:
            font = ImageFont.load_default()
        
        # Get text dimensions
        bbox = draw.textbbox((0, 0), text, font=font)
        text_width = bbox[2] - bbox[0]
        text_height = bbox[3] - bbox[1]
        
        # Create a separate image for rotated text
        txt_img = Image.new('RGBA', (text_width + 20, text_height + 20), (0, 0, 0, 0))
        txt_draw = ImageDraw.Draw(txt_img)
        txt_draw.text((10, 10), text, fill=text_color, font=font)
        
        # Rotate 90 degrees (text reads from bottom to top)
        rotated = txt_img.rotate(90, expand=True)
        
        # Calculate position to center on spine
        spine_center_x = spine_start_px + (spine_width_px // 2)
        x = spine_center_x - (rotated.width // 2)
        y = (height_px - rotated.height) // 2
        
        # Note: We can't paste RGBA onto the draw object directly
        # The cover image needs to handle this differently
        return rotated, (x, y)
    
    def create_cover_preview(self, calculator, front_image_path, back_image_path,
                             spine_color, preview_size=(800, 600)):
        """Create a smaller preview of the cover"""
        cover = self.generate_cover(
            calculator, front_image_path, back_image_path,
            spine_color, "", "#000000"
        )
        
        # Create thumbnail
        cover.thumbnail(preview_size, Image.Resampling.LANCZOS)
        
        return cover
    
    def generate_cover_pdf(self, calculator, front_image_path, back_image_path,
                           spine_color, spine_text, spine_text_color, output_path,
                           progress_callback=None):
        """
        Generate and save a high-quality PDF cover
        
        Returns:
            tuple: (success, message)
        """
        try:
            cover = self.generate_cover(
                calculator, front_image_path, back_image_path,
                spine_color, spine_text, spine_text_color,
                progress_callback=progress_callback
            )
            
            # Save as high-quality PDF
            cover.save(
                output_path,
                'PDF',
                resolution=self.dpi,
                quality=100
            )
            
            # Get file info
            file_size = os.path.getsize(output_path)
            size_mb = file_size / (1024 * 1024)
            
            dims = calculator.calculate_cover_dimensions()
            
            return True, f"Cover saved successfully!\nDimensions: {dims['full_width']:.3f}\" × {dims['full_height']:.3f}\"\nSpine: {dims['spine_width']:.3f}\"\nSize: {size_mb:.2f} MB"
            
        except Exception as e:
            return False, f"Error generating cover: {str(e)}"


# Example usage
if __name__ == "__main__":
    from cover_calculator import KDPCoverCalculator
    
    calc = KDPCoverCalculator(
        page_width=8.5,
        page_height=8.5,
        page_count=50,
        paper_type="White Paper",
        has_bleed=True
    )
    
    generator = CoverGenerator()
    print("Cover dimensions:")
    print(calc.get_cover_summary())
