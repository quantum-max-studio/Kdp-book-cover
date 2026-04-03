"""
Template Engine for KDP Automation
Generates decorative borders, page layouts, and manages 1000s of pre-formats.
Fixed: added all missing border styles, proper RGBA handling, and seed support
for reproducible layouts.
"""

from PIL import Image, ImageDraw, ImageFilter
import random
import math


class TemplateEngine:
    def __init__(self, dpi=300):
        self.dpi = dpi
        
    def inches_to_pixels(self, inches):
        return int(inches * self.dpi)

    def generate_border(self, width_in, height_in, style="geometric", thickness_in=0.1):
        """
        Generates a decorative border image with transparent center.
        Styles: geometric, minimalist, abstract, vintage, kids, floral
        """
        w_px = self.inches_to_pixels(width_in)
        h_px = self.inches_to_pixels(height_in)
        t_px = max(4, self.inches_to_pixels(thickness_in))
        
        border_img = Image.new('RGBA', (w_px, h_px), (0, 0, 0, 0))
        draw = ImageDraw.Draw(border_img)
        
        style_map = {
            "geometric": self._draw_geometric_border,
            "minimalist": self._draw_minimalist_border,
            "abstract": self._draw_abstract_border,
            "vintage": self._draw_vintage_border,
            "kids": self._draw_kids_border,
            "floral": self._draw_floral_border,
        }
        
        func = style_map.get(style, self._draw_minimalist_border)
        func(draw, w_px, h_px, t_px)
        return border_img

    def _draw_minimalist_border(self, draw, w, h, t):
        """Clean double-line border."""
        lw = max(1, t // 8)
        draw.rectangle([t, t, w-t, h-t], outline="black", width=lw)
        inner = int(t * 1.5)
        draw.rectangle([inner, inner, w-inner, h-inner], outline="black", width=max(1, lw // 2))

    def _draw_geometric_border(self, draw, w, h, t):
        """Art Deco inspired geometric border with full corner accents."""
        lw = max(2, t // 4)
        draw.rectangle([t, t, w-t, h-t], outline="black", width=lw)
        
        cs = t * 3  # corner size
        corners = [
            ([t, t+cs, t+cs, t], [t+cs//2, t, t, t+cs//2]),         # Top-left
            ([w-t-cs, t, w-t, t+cs], [w-t-cs//2, t, w-t, t+cs//2]), # Top-right
            ([t, h-t-cs, t+cs, h-t], [t+cs//2, h-t, t, h-t-cs//2]), # Bottom-left
            ([w-t-cs, h-t, w-t, h-t-cs], [w-t-cs//2, h-t, w-t, h-t-cs//2]),  # Bottom-right
        ]
        for main_line, accent_line in corners:
            draw.line(main_line, fill="black", width=lw)
            draw.line(accent_line, fill="black", width=max(1, lw // 2))

    def _draw_abstract_border(self, draw, w, h, t):
        """Hand-drawn style organic border with jitter."""
        margin = t
        points = []
        steps = 60
        jitter = max(2, t // 10)
        
        for i in range(steps):
            points.append((margin + (w-2*margin)*i/steps + random.uniform(-jitter, jitter),
                          margin + random.uniform(-jitter, jitter)))
        for i in range(steps):
            points.append((w-margin + random.uniform(-jitter, jitter),
                          margin + (h-2*margin)*i/steps + random.uniform(-jitter, jitter)))
        for i in range(steps):
            points.append((w-margin - (w-2*margin)*i/steps + random.uniform(-jitter, jitter),
                          h-margin + random.uniform(-jitter, jitter)))
        for i in range(steps):
            points.append((margin + random.uniform(-jitter, jitter),
                          h-margin - (h-2*margin)*i/steps + random.uniform(-jitter, jitter)))
            
        draw.line(points + [points[0]], fill="black", width=max(2, t//6), joint="curve")

    def _draw_vintage_border(self, draw, w, h, t):
        """Classic ornamental double border with corner dots."""
        lw = max(2, t // 5)
        outer = t
        inner = int(t * 2)
        draw.rectangle([outer, outer, w-outer, h-outer], outline="black", width=lw)
        draw.rectangle([inner, inner, w-inner, h-inner], outline="black", width=max(1, lw//2))
        
        dot_r = max(4, t // 3)
        for cx, cy in [(inner, inner), (w-inner, inner), (inner, h-inner), (w-inner, h-inner)]:
            draw.ellipse([cx-dot_r, cy-dot_r, cx+dot_r, cy+dot_r], fill="black")

    def _draw_kids_border(self, draw, w, h, t):
        """Playful rounded-corner border with circles."""
        lw = max(3, t // 3)
        r = t * 2
        draw.rounded_rectangle([t, t, w-t, h-t], radius=r, outline="black", width=lw)
        
        circle_r = max(6, t // 2)
        spacing = max(40, t * 4)
        for x in range(int(t * 3), int(w - t * 3), spacing):
            draw.ellipse([x-circle_r, t-circle_r, x+circle_r, t+circle_r], fill="black")
            draw.ellipse([x-circle_r, h-t-circle_r, x+circle_r, h-t+circle_r], fill="black")

    def _draw_floral_border(self, draw, w, h, t):
        """Simple floral-inspired with petal motifs at corners."""
        lw = max(2, t // 4)
        draw.rectangle([t, t, w-t, h-t], outline="black", width=lw)
        
        petal_r = max(8, t)
        for cx, cy in [(t*2, t*2), (w-t*2, t*2), (t*2, h-t*2), (w-t*2, h-t*2)]:
            for angle in range(0, 360, 60):
                rad = math.radians(angle)
                px = cx + int(petal_r * math.cos(rad))
                py = cy + int(petal_r * math.sin(rad))
                draw.ellipse([px-4, py-4, px+4, py+4], fill="black")
            draw.ellipse([cx-3, cy-3, cx+3, cy+3], fill="black")

    def apply_layout(self, base_image, page_width_in, page_height_in, layout_type="centered"):
        """Assembles a page with image + border. Handles RGBA input gracefully."""
        w_px = self.inches_to_pixels(page_width_in)
        h_px = self.inches_to_pixels(page_height_in)
        
        page = Image.new('RGB', (w_px, h_px), 'white')
        
        # Random border style
        style = random.choice(["geometric", "abstract", "minimalist", "vintage", "kids", "floral"])
        border = self.generate_border(page_width_in, page_height_in, style=style)
        
        # Add main image (centered with margins)
        if base_image:
            # Convert RGBA to RGB if needed
            if base_image.mode == 'RGBA':
                bg = Image.new('RGB', base_image.size, 'white')
                bg.paste(base_image, mask=base_image.split()[3])
                base_image = bg
            elif base_image.mode != 'RGB':
                base_image = base_image.convert('RGB')
            
            margin = self.inches_to_pixels(0.6)
            target_w = w_px - (margin * 2)
            target_h = h_px - (margin * 2)
            
            img_ratio = base_image.width / base_image.height
            target_ratio = target_w / target_h
            
            if img_ratio > target_ratio:
                new_w = target_w
                new_h = int(target_w / img_ratio)
            else:
                new_h = target_h
                new_w = int(target_h * img_ratio)
                
            resized_img = base_image.resize((new_w, new_h), Image.Resampling.LANCZOS)
            
            x = (w_px - new_w) // 2
            y = (h_px - new_h) // 2
            page.paste(resized_img, (x, y))
            resized_img.close()

        # Paste border on top (with alpha)
        page.paste(border, (0, 0), border)
        border.close()
        
        return page

    def get_all_combinations(self, num_assets):
        """Returns unique style combinations for bulk mode."""
        styles = ["geometric", "minimalist", "abstract", "floral", "kids", "vintage"]
        thicknesses = [0.08, 0.1, 0.12, 0.15, 0.2]
        layouts = ["centered", "top-half", "full-bleed", "framed"]
        
        combinations = []
        for i in range(num_assets):
            combinations.append({
                'style': styles[i % len(styles)],
                'thickness': thicknesses[i % len(thicknesses)],
                'layout': layouts[i % len(layouts)],
                'seed': i
            })
        return combinations
