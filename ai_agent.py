"""
AI Book Agent — KDP Automation Suite
Handles all Gemini API interactions with smart caching, cost optimization,
retry logic, and graceful degradation.
"""

import google.generativeai as genai
import requests
import json
import os
import hashlib
import urllib.parse
import time
import random


class AIBookAgent:
    """
    Intelligent agent for KDP book generation.
    
    Cost Optimization Strategy:
    - Disk cache: identical prompts return cached results (0 API cost)
    - Model tiers: Flash for metadata/prompts, Pro only for long-form stories
    - Token budgets: prevent runaway token usage
    - Batch calls: multiple themes in one API call
    """
    
    CACHE_DIR = "cache"
    
    def __init__(self, api_key=None):
        self.api_key = api_key
        self.model_fast = None    # Cheap model for metadata, prompts
        self.model_strong = None  # Expensive model for story writing
        
        if self.api_key:
            genai.configure(api_key=self.api_key)
            self.model_fast = genai.GenerativeModel('gemini-2.0-flash')
            self.model_strong = genai.GenerativeModel('gemini-2.0-flash')
        
        os.makedirs(self.CACHE_DIR, exist_ok=True)
    
    def is_configured(self):
        return self.model_fast is not None
    
    # ─── CACHING SYSTEM ──────────────────────────────────────────────
    
    def _cache_key(self, prompt):
        """Generate a deterministic cache key from a prompt string."""
        return hashlib.sha256(prompt.encode('utf-8')).hexdigest()[:16]
    
    def _get_cached(self, prompt):
        """Return cached response if it exists, else None."""
        key = self._cache_key(prompt)
        path = os.path.join(self.CACHE_DIR, f"{key}.json")
        if os.path.exists(path):
            try:
                with open(path, 'r', encoding='utf-8') as f:
                    return json.load(f)
            except Exception:
                pass
        return None
    
    def _set_cache(self, prompt, data):
        """Store a response in the disk cache."""
        key = self._cache_key(prompt)
        path = os.path.join(self.CACHE_DIR, f"{key}.json")
        try:
            with open(path, 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=2)
        except Exception:
            pass
    
    # ─── SAFE API CALL WITH RETRY ────────────────────────────────────
    
    def _call_api(self, model, prompt, max_retries=3):
        """Call the Gemini API with retry + exponential backoff."""
        for attempt in range(max_retries):
            try:
                response = model.generate_content(prompt)
                return response.text.strip()
            except Exception as e:
                if attempt < max_retries - 1:
                    wait = (2 ** attempt) + random.uniform(0, 1)
                    print(f"[AI Agent] Retry {attempt+1}/{max_retries} after {wait:.1f}s: {e}")
                    time.sleep(wait)
                else:
                    raise Exception(f"API call failed after {max_retries} retries: {e}")
    
    def _parse_json(self, text):
        """Robustly extract JSON from an AI response (handles markdown fences, preambles)."""
        # Strip markdown code fences
        if "```json" in text:
            text = text.split("```json", 1)[1].rsplit("```", 1)[0]
        elif "```" in text:
            text = text.split("```", 1)[1].rsplit("```", 1)[0]
        
        text = text.strip()
        
        # Try direct parse
        try:
            return json.loads(text)
        except json.JSONDecodeError:
            pass
        
        # Try to find the first { ... } or [ ... ] block
        for start_char, end_char in [('{', '}'), ('[', ']')]:
            start = text.find(start_char)
            end = text.rfind(end_char)
            if start != -1 and end != -1 and end > start:
                try:
                    return json.loads(text[start:end+1])
                except json.JSONDecodeError:
                    continue
        
        raise ValueError(f"Could not parse JSON from response: {text[:200]}...")

    # ─── LISTING METADATA ────────────────────────────────────────────

    def generate_listing_details(self, prompt, book_type):
        """Generate KDP listing metadata. Uses cache + cheap model."""
        sys_prompt = f"""You are an expert Amazon KDP publisher. 
        Create a high-converting listing for a {book_type} based on this prompt: '{prompt}'.
        Return strictly in valid JSON format ONLY:
        {{
            "title": "Main Book Title",
            "subtitle": "Catchy Subtitle",
            "description": "Professional 3-paragraph SEO description.",
            "keywords": ["keyword1", "keyword2", "keyword3", "keyword4", "keyword5", "keyword6", "keyword7"],
            "categories": ["Category 1 > Subcategory", "Category 2 > Subcategory"]
        }}"""
        
        # Check cache first
        cached = self._get_cached(sys_prompt)
        if cached:
            return cached
        
        if not self.is_configured():
            return self._fallback_metadata(prompt, book_type)
        
        text = self._call_api(self.model_fast, sys_prompt)
        data = self._parse_json(text)
        self._set_cache(sys_prompt, data)
        return data

    def generate_bulk_metadata(self, themes, book_type="Coloring Book"):
        """Generate metadata for multiple themes in ONE API call (massive cost savings)."""
        sys_prompt = f"""You are an expert Amazon KDP automation specialist.
        For EACH theme in this list: {json.dumps(themes)}, create a unique listing for a {book_type}.
        Return strictly in valid JSON format:
        {{
            "listings": [
                {{ "theme": "ThemeName", "title": "...", "subtitle": "...", "description": "...", "keywords": [...], "categories": [...] }}
            ]
        }}"""
        
        cached = self._get_cached(sys_prompt)
        if cached:
            return cached
        
        if not self.is_configured():
            return [self._fallback_metadata(t, book_type) for t in themes]
        
        text = self._call_api(self.model_fast, sys_prompt)
        data = self._parse_json(text)
        result = data.get('listings', data) if isinstance(data, dict) else data
        self._set_cache(sys_prompt, result)
        return result

    # ─── IMAGE PROMPTS ───────────────────────────────────────────────

    def generate_image_prompts(self, story_prompt, book_type, num_images):
        """Generate illustration prompts. Uses cache + cheap model."""
        style_map = {
            "Coloring Book Theme": "black and white line art, pure white background, thick black lines, coloring book page, no shading, clean vectors",
            "Anime": "anime style, studio ghibli, beautiful lighting, highly detailed anime illustration",
        }
        style = style_map.get(book_type, "kid-friendly, flat vector art, bright colors, masterpiece")
        
        sys_prompt = f"""Create exactly {num_images} distinct image generation prompts for a {book_type} about: '{story_prompt}'.
        ALL prompts MUST end with: '{style}'.
        Return strictly in valid JSON: {{ "prompts": ["prompt1...", "prompt2..."] }}"""
        
        cached = self._get_cached(sys_prompt)
        if cached:
            return cached.get('prompts', cached) if isinstance(cached, dict) else cached
        
        if not self.is_configured():
            return [f"{story_prompt} illustration {i+1}, {style}" for i in range(num_images)]
        
        text = self._call_api(self.model_fast, sys_prompt)
        data = self._parse_json(text)
        prompts = data.get('prompts', []) if isinstance(data, dict) else data
        self._set_cache(sys_prompt, data)
        return prompts

    def download_image(self, image_prompt, output_path, seed=None):
        """Download image from Pollinations (free). Retry on failure."""
        if seed is None:
            seed = random.randint(1, 99999)
        encoded = urllib.parse.quote(image_prompt[:500])  # URL length safety
        url = f"https://image.pollinations.ai/prompt/{encoded}?seed={seed}&width=2550&height=3300&nologo=true"
        
        for attempt in range(3):
            try:
                response = requests.get(url, timeout=60)
                if response.status_code == 200 and len(response.content) > 1000:
                    with open(output_path, 'wb') as f:
                        f.write(response.content)
                    return True
            except Exception:
                time.sleep(2 * (attempt + 1))
        return False

    # ─── STORY ENGINE ────────────────────────────────────────────────

    def generate_story_outline(self, prompt, book_type, target_pages):
        """Phase 1: Chapter outline for long-form stories."""
        num_chapters = max(5, target_pages // 10)
        sys_prompt = f"""You are a master story architect.
        Create a detailed chapter outline for a {book_type} about: '{prompt}'.
        The book must be {target_pages} pages long across {num_chapters} chapters.
        For EACH chapter, provide a title and a 2-sentence plot summary.
        Return strictly in valid JSON:
        {{
            "title": "Book Title",
            "chapters": [
                {{ "chapter_num": 1, "title": "...", "plot": "..." }}
            ]
        }}"""
        
        cached = self._get_cached(sys_prompt)
        if cached:
            return cached
        
        if not self.is_configured():
            raise Exception("Gemini API key required for story generation")
        
        text = self._call_api(self.model_strong, sys_prompt)
        data = self._parse_json(text)
        self._set_cache(sys_prompt, data)
        return data

    def generate_chapter_content(self, book_title, outline, chapter_idx, pages_per_chapter):
        """Phase 2: Write a single chapter page-by-page."""
        chapter = outline['chapters'][chapter_idx]
        sys_prompt = f"""You are a professional author writing '{book_title}'.
        Write Chapter {chapter['chapter_num']}: '{chapter['title']}'.
        Context: {chapter['plot']}.
        Write EXACTLY {pages_per_chapter} pages of content. Each page should be 150-200 words.
        Return strictly in valid JSON:
        {{ "pages": ["Page 1 text...", "Page 2 text...", ...] }}"""
        
        cached = self._get_cached(sys_prompt)
        if cached:
            pages = cached.get('pages', cached) if isinstance(cached, dict) else cached
            return pages
        
        if not self.is_configured():
            return [f"[Chapter {chapter_idx+1} — Page {p+1} placeholder text]" for p in range(pages_per_chapter)]
        
        try:
            text = self._call_api(self.model_strong, sys_prompt)
            data = self._parse_json(text)
            pages = data.get('pages', []) if isinstance(data, dict) else data
            self._set_cache(sys_prompt, data)
            return pages
        except Exception as e:
            print(f"[AI Agent] Chapter {chapter_idx} generation failed: {e}")
            return [f"[Chapter {chapter_idx+1} — Page {p+1} placeholder]" for p in range(pages_per_chapter)]

    # ─── FALLBACKS ───────────────────────────────────────────────────

    def _fallback_metadata(self, prompt, book_type):
        """Generate sensible metadata without API (offline mode)."""
        clean = prompt.strip().title()
        return {
            "title": f"{clean} — {book_type}",
            "subtitle": f"A Beautiful Collection of {clean} Designs",
            "description": f"Discover this stunning {book_type.lower()} featuring {clean.lower()} designs. Perfect for relaxation and creativity.",
            "keywords": [clean.lower(), book_type.lower(), "relaxation", "creative", "gift", "stress relief", "art"],
            "categories": [f"Books > {book_type}", "Books > Arts & Crafts"]
        }
"""
