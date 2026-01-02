"""
Image Processor for Amazon KDP Book Creator
Handles image resizing, centering, and quality optimization
"""

from PIL import Image
import os

class ImageProcessor:
    """Process images for KDP book interior pages"""
    
    def __init__(self, dpi=300):
        self.dpi = dpi
    
    def inches_to_pixels(self, inches):
        """Convert inches to pixels at current DPI"""
        return int(inches * self.dpi)
    
    def create_page_with_centered_image(self, image_path, page_width_in, page_height_in, border_in):
        """
        Create a page with the image centered and bordered
        
        Args:
            image_path: Path to the source image
            page_width_in: Page width in inches
            page_height_in: Page height in inches
            border_in: Total border size in inches (will be split equally on all sides)
        
        Returns:
            PIL Image object of the complete page at 300 DPI
        """
        # Calculate dimensions in pixels
        page_width_px = self.inches_to_pixels(page_width_in)
        page_height_px = self.inches_to_pixels(page_height_in)
        
        # Border per side (total border divided by 2 for each dimension)
        border_per_side_in = border_in / 2
        border_per_side_px = self.inches_to_pixels(border_per_side_in)
        
        # Calculate interior area dimensions
        interior_width_px = page_width_px - (2 * border_per_side_px)
        interior_height_px = page_height_px - (2 * border_per_side_px)
        
        # Create white page
        page = Image.new('RGB', (page_width_px, page_height_px), 'white')
        
        # Load and process the source image
        try:
            source_img = Image.open(image_path)
            
            # Convert to RGB if necessary (handles RGBA, P mode, etc.)
            if source_img.mode != 'RGB':
                # Create white background for transparency
                if source_img.mode == 'RGBA' or source_img.mode == 'P':
                    background = Image.new('RGB', source_img.size, 'white')
                    if source_img.mode == 'P':
                        source_img = source_img.convert('RGBA')
                    background.paste(source_img, mask=source_img.split()[-1] if source_img.mode == 'RGBA' else None)
                    source_img = background
                else:
                    source_img = source_img.convert('RGB')
            
            # Calculate scaling to fit interior area while maintaining aspect ratio
            img_width, img_height = source_img.size
            
            # Calculate scale factors
            width_scale = interior_width_px / img_width
            height_scale = interior_height_px / img_height
            
            # Use the smaller scale to ensure image fits within interior area
            scale = min(width_scale, height_scale)
            
            # Calculate new dimensions
            new_width = int(img_width * scale)
            new_height = int(img_height * scale)
            
            # Resize image with high-quality resampling
            resized_img = source_img.resize((new_width, new_height), Image.Resampling.LANCZOS)
            
            # Calculate position to center image on page
            x_offset = (page_width_px - new_width) // 2
            y_offset = (page_height_px - new_height) // 2
            
            # Paste resized image onto page
            page.paste(resized_img, (x_offset, y_offset))
            
        except Exception as e:
            print(f"Error processing image {image_path}: {e}")
            # Return blank page on error
        
        return page
    
    def create_blank_page(self, page_width_in, page_height_in):
        """
        Create a blank white page
        
        Args:
            page_width_in: Page width in inches
            page_height_in: Page height in inches
        
        Returns:
            PIL Image object of blank white page at 300 DPI
        """
        page_width_px = self.inches_to_pixels(page_width_in)
        page_height_px = self.inches_to_pixels(page_height_in)
        
        return Image.new('RGB', (page_width_px, page_height_px), 'white')
    
    def get_image_info(self, image_path):
        """
        Get information about an image
        
        Returns:
            dict with width, height, format, mode
        """
        try:
            with Image.open(image_path) as img:
                return {
                    'width': img.width,
                    'height': img.height,
                    'format': img.format,
                    'mode': img.mode,
                    'filename': os.path.basename(image_path)
                }
        except Exception as e:
            return {
                'error': str(e),
                'filename': os.path.basename(image_path)
            }
    
    def create_preview(self, image_path, page_width_in, page_height_in, border_in, preview_size=(400, 400)):
        """
        Create a preview thumbnail of how the page will look
        
        Args:
            image_path: Path to source image
            page_width_in: Page width in inches
            page_height_in: Page height in inches
            border_in: Total border size in inches
            preview_size: Tuple of (width, height) for preview
        
        Returns:
            PIL Image thumbnail for preview
        """
        # Create full page
        full_page = self.create_page_with_centered_image(
            image_path, page_width_in, page_height_in, border_in
        )
        
        # Create thumbnail maintaining aspect ratio
        full_page.thumbnail(preview_size, Image.Resampling.LANCZOS)
        
        return full_page


def validate_image(image_path):
    """
    Validate that a file is a valid image
    
    Returns:
        tuple: (is_valid, error_message or None)
    """
    try:
        with Image.open(image_path) as img:
            img.verify()
        return True, None
    except Exception as e:
        return False, str(e)
