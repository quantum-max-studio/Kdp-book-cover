"""
Bulk Generator for KDP Automation
Automates creation of 100s of books from local asset folders.
Fixed: dead imports, memory leaks, missing blank_reverse pass-through.
"""

import os
import random
import json
import time
from pathlib import Path
from pdf_generator import PDFGenerator
from ai_agent import AIBookAgent
from kdp_sizes import get_size_dimensions


class BulkGenerator:
    def __init__(self, api_key=None, dpi=300):
        self.dpi = dpi
        self.pdf_gen = PDFGenerator(dpi)
        self.ai_agent = AIBookAgent(api_key)
        self.stop_requested = False
        
    def find_assets(self, base_dir, extensions=('.png', '.jpg', '.jpeg', '.bmp', '.tiff', '.webp')):
        """Recursively find all image assets in a directory."""
        assets = []
        for root, _, files in os.walk(base_dir):
            for file in files:
                if file.lower().endswith(extensions):
                    full_path = os.path.join(root, file)
                    # Skip tiny files (likely thumbnails or broken images)
                    if os.path.getsize(full_path) > 1024:
                        assets.append(full_path)
        return sorted(assets)

    def process_batch(self, input_dir, output_dir, config, progress_callback=None):
        """
        Main bulk processing loop.
        
        config: {
            'page_count': 50,
            'book_size': "8.5 x 11 in",
            'theme': "Animals",
            'num_books': 10,
            'include_borders': True,
            'border_style': "random",
            'blank_reverse': True
        }
        """
        os.makedirs(output_dir, exist_ok=True)
        
        all_assets = self.find_assets(input_dir)
        if not all_assets:
            return False, f"No image assets found in: {input_dir}"
            
        books_created = 0
        num_books = int(config.get('num_books', 5))
        page_count = int(config.get('page_count', 50))
        w_in, h_in = get_size_dimensions(config.get('book_size', '8.5 x 11 in'))
        
        # Generate all metadata in ONE batch call (cost optimization)
        themes = [f"{config.get('theme', 'General')} Volume {i+1}" for i in range(num_books)]
        all_metadata = []
        if self.ai_agent.is_configured():
            try:
                all_metadata = self.ai_agent.generate_bulk_metadata(themes, "Coloring Book")
            except Exception as e:
                print(f"[BulkGen] Batch metadata failed, falling back to per-book: {e}")
        
        for i in range(num_books):
            if self.stop_requested:
                break
                
            book_id = f"book_{i+1:03d}_{int(time.time())}"
            book_folder = os.path.join(output_dir, book_id)
            os.makedirs(book_folder, exist_ok=True)
            
            if progress_callback:
                progress_callback(i + 1, num_books, f"Generating book {i+1}/{num_books}...")

            # 1. Select Assets (Randomized, no duplicates)
            blank_reverse = config.get('blank_reverse', True)
            images_needed = page_count // (2 if blank_reverse else 1)
            sample_size = min(len(all_assets), images_needed)
            book_assets = random.sample(all_assets, sample_size)
            
            # 2. Save Metadata
            if i < len(all_metadata):
                metadata = all_metadata[i]
            else:
                metadata = self.ai_agent._fallback_metadata(config.get('theme', 'General'), "Coloring Book")
            
            try:
                with open(os.path.join(book_folder, "metadata.json"), 'w', encoding='utf-8') as f:
                    json.dump(metadata, f, indent=4, ensure_ascii=False)
            except Exception as e:
                print(f"[BulkGen] Metadata save failed: {e}")
            
            # 3. Generate Interior PDF
            interior_path = os.path.join(book_folder, "interior.pdf")
            success, msg = self.pdf_gen.generate_templated_interior(
                interior_path, book_assets, w_in, h_in,
                include_borders=config.get('include_borders', True),
                border_style=config.get('border_style', "random"),
                add_page_numbers=True,
                blank_reverse=blank_reverse
            )
            
            if success:
                books_created += 1
            else:
                print(f"[BulkGen] Book {i+1} interior failed: {msg}")
            
        return True, f"Successfully generated {books_created}/{num_books} books in {output_dir}"

    def request_stop(self):
        self.stop_requested = True
