"""
PDF Generator for Amazon KDP Book Creator
High-quality 300 DPI PDF generation for print-ready book interiors
"""

from reportlab.lib.pagesizes import inch
from reportlab.pdfgen import canvas
from reportlab.lib.utils import ImageReader
from PIL import Image
import io
import os


class PDFGenerator:
    """Generate high-quality PDFs for Amazon KDP"""
    
    def __init__(self, dpi=300):
        self.dpi = dpi
    
    def generate_book_pdf(self, output_path, pages, page_width_in, page_height_in, 
                          progress_callback=None):
        """
        Generate a PDF book from a list of PIL Image pages
        
        Args:
            output_path: Path for output PDF file
            pages: List of PIL Image objects (already at correct size/DPI)
            page_width_in: Page width in inches
            page_height_in: Page height in inches
            progress_callback: Optional callback function(current, total) for progress updates
        
        Returns:
            True if successful, False otherwise
        """
        try:
            # Create PDF canvas with correct page size
            page_size = (page_width_in * inch, page_height_in * inch)
            c = canvas.Canvas(output_path, pagesize=page_size)
            
            # Set PDF metadata
            c.setTitle("KDP Book Interior")
            c.setAuthor("KDP Book Creator")
            c.setSubject("Coloring Book Interior")
            c.setCreator("KDP Book Creator - 300 DPI")
            
            total_pages = len(pages)
            
            for idx, page_img in enumerate(pages):
                if progress_callback:
                    progress_callback(idx + 1, total_pages)
                
                # Convert PIL Image to bytes for ReportLab
                img_buffer = io.BytesIO()
                
                # Save at maximum quality
                page_img.save(img_buffer, format='PNG', dpi=(self.dpi, self.dpi))
                img_buffer.seek(0)
                
                # Create ImageReader from buffer
                img_reader = ImageReader(img_buffer)
                
                # Draw image to fill the entire page
                c.drawImage(
                    img_reader,
                    0, 0,
                    width=page_width_in * inch,
                    height=page_height_in * inch,
                    preserveAspectRatio=False
                )
                
                # Add new page (except for last page)
                if idx < total_pages - 1:
                    c.showPage()
                
                # Close the buffer
                img_buffer.close()
            
            # Save the PDF
            c.save()
            
            return True
            
        except Exception as e:
            print(f"Error generating PDF: {e}")
            return False
    
    def generate_book_from_images(self, output_path, image_paths, page_width_in, page_height_in,
                                   border_in, insert_blank_pages=True, progress_callback=None):
        """
        Generate a complete book PDF from source images
        
        Args:
            output_path: Path for output PDF file
            image_paths: List of paths to source images
            page_width_in: Page width in inches
            page_height_in: Page height in inches
            border_in: Total border size in inches
            insert_blank_pages: If True, insert blank page after each image page
            progress_callback: Optional callback function(current, total, status) for progress
        
        Returns:
            tuple: (success, message)
        """
        from image_processor import ImageProcessor
        
        processor = ImageProcessor(self.dpi)
        pages = []
        
        total_images = len(image_paths)
        
        # Process each image
        for idx, image_path in enumerate(image_paths):
            if progress_callback:
                progress_callback(idx + 1, total_images * 2, f"Processing image {idx + 1}/{total_images}")
            
            # Create page with centered image
            page = processor.create_page_with_centered_image(
                image_path, page_width_in, page_height_in, border_in
            )
            pages.append(page)
            
            # Add blank page after (for coloring books - prevents bleed-through)
            if insert_blank_pages:
                blank_page = processor.create_blank_page(page_width_in, page_height_in)
                pages.append(blank_page)
        
        # Generate PDF
        if progress_callback:
            progress_callback(total_images * 2, total_images * 2, "Generating PDF...")
        
        def pdf_progress(current, total):
            if progress_callback:
                progress_callback(current, total, f"Writing page {current}/{total}")
        
        success = self.generate_book_pdf(
            output_path, pages, page_width_in, page_height_in, pdf_progress
        )
        
        if success:
            # Calculate file size
            file_size = os.path.getsize(output_path)
            size_mb = file_size / (1024 * 1024)
            return True, f"PDF created successfully! ({len(pages)} pages, {size_mb:.2f} MB)"
        else:
            return False, "Failed to generate PDF"


def get_pdf_info(pdf_path):
    """
    Get information about a generated PDF
    
    Returns:
        dict with file info
    """
    try:
        file_size = os.path.getsize(pdf_path)
        return {
            'path': pdf_path,
            'size_bytes': file_size,
            'size_mb': file_size / (1024 * 1024),
            'exists': True
        }
    except Exception as e:
        return {
            'error': str(e),
            'exists': False
        }
