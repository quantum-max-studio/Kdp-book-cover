"""
Amazon KDP Book Creator — Web Application
Flask-based web server with full automation suite.
Fixed: all missing imports, session memory leaks, story page count bug.
"""

from flask import Flask, request, jsonify, send_file, send_from_directory
import os
import io
import uuid
import json
import threading
import tempfile
import time
from web_cover_generator import WebCoverGenerator, get_paper_types
from kdp_sizes import KDP_SIZES, get_size_names
from bulk_generator import BulkGenerator
from pdf_generator import PDFGenerator
from ai_agent import AIBookAgent

app = Flask(__name__, static_folder='static', template_folder='static')

# ─── STATE MANAGEMENT ────────────────────────────────────────────────
generators = {}            # session_id -> WebCoverGenerator
bulk_tasks = {}            # session_id -> {status, progress, message}
session_timestamps = {}    # session_id -> last_access_time

PROJECTS_DIR = 'projects'
os.makedirs(PROJECTS_DIR, exist_ok=True)
os.makedirs('cache', exist_ok=True)

MAX_SESSION_AGE = 3600  # 1 hour


def get_generator(session_id):
    """Get or create generator for session, with timestamp tracking."""
    session_timestamps[session_id] = time.time()
    if session_id not in generators:
        generators[session_id] = WebCoverGenerator(dpi=300)
    return generators[session_id]


def cleanup_old_sessions():
    """Remove sessions older than MAX_SESSION_AGE to prevent memory leaks."""
    now = time.time()
    expired = [sid for sid, ts in session_timestamps.items() if now - ts > MAX_SESSION_AGE]
    for sid in expired:
        generators.pop(sid, None)
        bulk_tasks.pop(sid, None)
        session_timestamps.pop(sid, None)
    if expired:
        print(f"[Cleanup] Removed {len(expired)} expired sessions")


# ─── PROJECT PERSISTENCE ─────────────────────────────────────────────

def get_project_path(session_id):
    safe_id = "".join(c for c in session_id if c.isalnum() or c in ('_', '-'))
    return os.path.join(PROJECTS_DIR, f"{safe_id}.json")


def load_project(session_id):
    path = get_project_path(session_id)
    if os.path.exists(path):
        try:
            with open(path, 'r', encoding='utf-8') as f:
                return json.load(f)
        except Exception:
            return None
    return None


def save_project(session_id, data):
    path = get_project_path(session_id)
    with open(path, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=2, ensure_ascii=False)


# ─── ROUTES: STATIC ──────────────────────────────────────────────────

@app.route('/')
def index():
    """Serve main application page."""
    cleanup_old_sessions()
    return send_from_directory('static', 'index.html')


@app.route('/api/kdp-sizes', methods=['GET'])
def get_kdp_sizes():
    """Return all available KDP sizes."""
    sizes = [{'name': name, 'width': w, 'height': h} for name, (w, h) in KDP_SIZES.items()]
    return jsonify({'sizes': sizes, 'paper_types': get_paper_types()})


# ─── ROUTES: COVER CREATOR ───────────────────────────────────────────

@app.route('/api/upload-template', methods=['POST'])
def upload_template():
    if 'file' not in request.files:
        return jsonify({'error': 'No file provided'}), 400
    
    file = request.files['file']
    if file.filename == '':
        return jsonify({'error': 'No file selected'}), 400
    
    session_id = request.form.get('session_id', str(uuid.uuid4()))
    generator = get_generator(session_id)
    
    try:
        image_bytes = file.read()
        dimensions = generator.detect_template_dimensions(image_bytes)
        return jsonify({
            'success': True, 'session_id': session_id,
            'dimensions': dimensions,
            'message': f"Template loaded: {dimensions['width_px']}x{dimensions['height_px']} px"
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/upload-front', methods=['POST'])
def upload_front():
    if 'file' not in request.files:
        return jsonify({'error': 'No file provided'}), 400
    
    file = request.files['file']
    session_id = request.form.get('session_id')
    if not session_id:
        return jsonify({'error': 'No session ID'}), 400
    
    generator = get_generator(session_id)
    try:
        size = generator.set_front_image(file.read())
        return jsonify({'success': True, 'size': size, 'message': f"Front cover loaded: {size['width']}x{size['height']} px"})
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/upload-back', methods=['POST'])
def upload_back():
    if 'file' not in request.files:
        return jsonify({'error': 'No file provided'}), 400
    
    file = request.files['file']
    session_id = request.form.get('session_id')
    if not session_id:
        return jsonify({'error': 'No session ID'}), 400
    
    generator = get_generator(session_id)
    try:
        size = generator.set_back_image(file.read())
        return jsonify({'success': True, 'size': size, 'message': f"Back cover loaded: {size['width']}x{size['height']} px"})
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/generate-preview', methods=['POST'])
def generate_preview():
    data = request.json
    session_id = data.get('session_id')
    if not session_id:
        return jsonify({'error': 'No session ID'}), 400
    
    generator = get_generator(session_id)
    
    try:
        layout = generator.calculate_layout_from_template(
            float(data.get('page_width', 8.5)), float(data.get('page_height', 8.5)),
            int(data.get('page_count', 50)), data.get('paper_type', 'White Paper')
        )
        preview_base64 = generator.generate_preview(
            layout, data.get('spine_color', '#FFFFFF'),
            data.get('spine_text', ''), data.get('spine_text_color', '#000000')
        )
        return jsonify({
            'success': True, 'preview': preview_base64,
            'layout': {
                'full_width_in': layout['full_width_in'], 'full_height_in': layout['full_height_in'],
                'full_width_px': layout['full_width_px'], 'full_height_px': layout['full_height_px'],
                'spine_width_in': layout['spine_width_in'], 'can_have_spine_text': layout['can_have_spine_text']
            }
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/generate-pdf', methods=['POST'])
def generate_pdf():
    data = request.json
    session_id = data.get('session_id')
    if not session_id:
        return jsonify({'error': 'No session ID'}), 400
    
    generator = get_generator(session_id)
    
    try:
        layout = generator.calculate_layout_from_template(
            float(data.get('page_width', 8.5)), float(data.get('page_height', 8.5)),
            int(data.get('page_count', 50)), data.get('paper_type', 'White Paper')
        )
        pdf_bytes = generator.generate_pdf(
            layout, data.get('spine_color', '#FFFFFF'),
            data.get('spine_text', ''), data.get('spine_text_color', '#000000')
        )
        filename = f"kdp_cover_{data.get('page_width', 8.5)}x{data.get('page_height', 8.5)}_{data.get('page_count', 50)}pages.pdf"
        return send_file(io.BytesIO(pdf_bytes), mimetype='application/pdf', as_attachment=True, download_name=filename)
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/status', methods=['GET'])
def get_status():
    session_id = request.args.get('session_id')
    if not session_id:
        return jsonify({'error': 'No session ID'}), 400
    generator = get_generator(session_id)
    return jsonify(generator.get_status())


@app.route('/api/clear', methods=['POST'])
def clear_session():
    data = request.json
    session_id = data.get('session_id')
    if session_id and session_id in generators:
        generators[session_id].clear()
        return jsonify({'success': True, 'message': 'Session cleared'})
    return jsonify({'success': True, 'message': 'Nothing to clear'})


# ─── ROUTES: BULK GENERATION ─────────────────────────────────────────

@app.route('/api/bulk-generate', methods=['POST'])
def bulk_generate():
    data = request.json
    session_id = data.get('session_id', str(uuid.uuid4()))
    api_key = data.get('api_key')
    
    input_dir = data.get('input_dir', '')
    output_dir = data.get('output_dir', os.path.join(os.path.expanduser("~"), "Desktop", "KDP_Bulk_Output"))
    
    if not input_dir or not os.path.exists(input_dir):
        return jsonify({'error': f"Input directory not found: {input_dir}"}), 400
        
    config = {
        'page_count': int(data.get('page_count', 50)),
        'book_size': data.get('book_size', "8.5 x 11 in"),
        'theme': data.get('theme', "General"),
        'num_books': int(data.get('num_books', 5)),
        'include_borders': data.get('include_borders', True),
        'border_style': data.get('border_style', "random"),
        'blank_reverse': data.get('blank_reverse', True)
    }
    
    bulk_tasks[session_id] = {'status': 'running', 'progress': 0, 'message': 'Initializing...'}
    
    def run_bulk():
        try:
            gen = BulkGenerator(api_key=api_key)
            
            def progress(curr, total, msg):
                bulk_tasks[session_id]['progress'] = int((curr / total) * 100)
                bulk_tasks[session_id]['message'] = msg
                
            success, msg = gen.process_batch(input_dir, output_dir, config, progress_callback=progress)
            bulk_tasks[session_id]['status'] = 'completed' if success else 'failed'
            bulk_tasks[session_id]['progress'] = 100 if success else bulk_tasks[session_id]['progress']
            bulk_tasks[session_id]['message'] = msg
        except Exception as e:
            bulk_tasks[session_id]['status'] = 'failed'
            bulk_tasks[session_id]['message'] = str(e)

    threading.Thread(target=run_bulk, daemon=True).start()
    return jsonify({'success': True, 'session_id': session_id, 'message': "Bulk generation started"})


@app.route('/api/bulk-status', methods=['GET'])
def get_bulk_status():
    session_id = request.args.get('session_id')
    if not session_id or session_id not in bulk_tasks:
        return jsonify({'status': 'unknown', 'progress': 0, 'message': 'No active task'}), 404
    return jsonify(bulk_tasks[session_id])


# ─── ROUTES: AI STORY ENGINE ─────────────────────────────────────────

@app.route('/api/ai-story-generate', methods=['POST'])
def ai_story_generate():
    data = request.json
    session_id = data.get('session_id', str(uuid.uuid4()))
    api_key = data.get('api_key')
    
    prompt = data.get('prompt')
    if not prompt:
        return jsonify({'error': 'No prompt provided'}), 400
        
    num_pages = int(data.get('num_pages', 24))
    book_type = data.get('book_type', 'Story Book')
    output_dir = data.get('output_dir', os.path.join(os.path.expanduser("~"), "Desktop", "KDP_AI_Stories"))
    os.makedirs(output_dir, exist_ok=True)
    
    bulk_tasks[session_id] = {'status': 'running', 'progress': 0, 'message': 'Generating story outline...'}
    
    def run_story_engine():
        try:
            agent = AIBookAgent(api_key=api_key)
            pdf_gen = PDFGenerator(300)
            
            # Step 1: Outline
            outline = agent.generate_story_outline(prompt, book_type, num_pages)
            bulk_tasks[session_id]['progress'] = 10
            bulk_tasks[session_id]['message'] = f"Outline: {outline.get('title', 'Untitled')}"
            
            # Step 2: Content Generation (Chunked) — Fixed page count distribution
            all_pages = []
            num_chapters = len(outline.get('chapters', []))
            if num_chapters == 0:
                raise Exception("AI returned empty chapter list")
            
            base_pages = num_pages // num_chapters
            remainder = num_pages % num_chapters
            
            for i in range(num_chapters):
                pages_for_this_chapter = base_pages + (1 if i < remainder else 0)
                ch_title = outline['chapters'][i].get('title', f'Chapter {i+1}')
                bulk_tasks[session_id]['message'] = f"Writing Ch.{i+1}: {ch_title}..."
                
                ch_pages = agent.generate_chapter_content(outline.get('title', ''), outline, i, pages_for_this_chapter)
                all_pages.extend(ch_pages)
                bulk_tasks[session_id]['progress'] = 10 + int((i + 1) / num_chapters * 55)
            
            # Step 3: Illustrations (1 per chapter — cost efficient)
            bulk_tasks[session_id]['message'] = "Generating illustrations..."
            img_paths = []
            try:
                img_prompts = agent.generate_image_prompts(prompt, book_type, num_chapters)
            except Exception:
                img_prompts = [f"{prompt} illustration {i+1}" for i in range(num_chapters)]
            
            temp_dir = tempfile.mkdtemp()
            for idx, p in enumerate(img_prompts):
                path = os.path.join(temp_dir, f"illus_{idx}.png")
                if agent.download_image(p, path):
                    img_paths.append(path)
                else:
                    img_paths.append(None)
                bulk_tasks[session_id]['progress'] = 65 + int((idx+1)/max(1, num_chapters) * 20)
            
            # Step 4: Map images to chapter start pages
            final_img_map = [None] * len(all_pages)
            page_offset = 0
            for i in range(num_chapters):
                pages_in_ch = base_pages + (1 if i < remainder else 0)
                if i < len(img_paths) and img_paths[i]:
                    final_img_map[page_offset] = img_paths[i]
                page_offset += pages_in_ch
            
            # Step 5: Assembly
            bulk_tasks[session_id]['message'] = "Assembling high-res PDF..."
            safe_title = "".join(c if c.isalnum() or c in (' ', '-', '_') else '' for c in outline.get('title', 'book'))
            output_pdf = os.path.join(output_dir, f"{safe_title.strip().replace(' ', '_')}.pdf")
            
            success, msg = pdf_gen.generate_ai_book(
                output_pdf, 8.5, 11, book_type, all_pages, final_img_map
            )
            
            if success:
                project_data = {
                    'title': outline.get('title', 'Untitled'),
                    'num_pages': len(all_pages),
                    'book_type': book_type,
                    'pages': [{'text': p, 'image': final_img_map[idx] if idx < len(final_img_map) else None} for idx, p in enumerate(all_pages)],
                    'output_pdf': output_pdf,
                    'session_id': session_id
                }
                save_project(session_id, project_data)
                
                bulk_tasks[session_id]['status'] = 'completed'
                bulk_tasks[session_id]['progress'] = 100
                bulk_tasks[session_id]['message'] = f"Done! {len(all_pages)} pages saved to {output_pdf}"
            else:
                bulk_tasks[session_id]['status'] = 'failed'
                bulk_tasks[session_id]['message'] = msg
                
        except Exception as e:
            bulk_tasks[session_id]['status'] = 'failed'
            bulk_tasks[session_id]['message'] = f"Error: {str(e)}"

    threading.Thread(target=run_story_engine, daemon=True).start()
    return jsonify({'success': True, 'session_id': session_id})


# ─── ROUTES: INTERACTIVE STUDIO ──────────────────────────────────────

@app.route('/api/project/status', methods=['GET'])
def project_status():
    session_id = request.args.get('session_id')
    if not session_id:
        return jsonify({'error': 'No session ID'}), 400
    project = load_project(session_id)
    if not project:
        return jsonify({'error': 'Project not found'}), 404
    return jsonify(project)


@app.route('/api/project/edit-page', methods=['POST'])
def project_edit_page():
    data = request.json
    session_id = data.get('session_id')
    page_idx = data.get('page_index')
    update = data.get('update', {})
    
    if session_id is None or page_idx is None:
        return jsonify({'error': 'Missing session_id or page_index'}), 400
    
    project = load_project(session_id)
    if not project:
        return jsonify({'error': 'Project not found'}), 404
    
    pages = project.get('pages', [])
    if page_idx < 0 or page_idx >= len(pages):
        return jsonify({'error': f'Page index {page_idx} out of range (0-{len(pages)-1})'}), 400
        
    pages[page_idx].update(update)
    save_project(session_id, project)
    return jsonify({'success': True, 'page': pages[page_idx]})


@app.route('/api/project/ai-refine', methods=['POST'])
def project_ai_refine():
    data = request.json
    session_id = data.get('session_id')
    page_idx = data.get('page_index')
    instruction = data.get('instruction', '')
    api_key = data.get('api_key')
    
    if not instruction:
        return jsonify({'error': 'No instruction provided'}), 400
    
    project = load_project(session_id)
    if not project:
        return jsonify({'error': 'Project not found'}), 404
    
    pages = project.get('pages', [])
    if page_idx is None or page_idx < 0 or page_idx >= len(pages):
        return jsonify({'error': 'Invalid page index'}), 400
        
    page = pages[page_idx]
    agent = AIBookAgent(api_key=api_key)
    
    if not agent.is_configured():
        return jsonify({'error': 'Gemini API key required for AI refinement'}), 400
    
    try:
        prompt = f"Current Page Text:\n{page.get('text', '')}\n\nInstruction: {instruction}\n\nRewrite the text according to the instruction. Return ONLY the new text, nothing else."
        refined_text = agent._call_api(agent.model_fast, prompt)
        
        page['text'] = refined_text
        save_project(session_id, project)
        return jsonify({'success': True, 'refined_text': refined_text})
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/cleanup', methods=['POST'])
def manual_cleanup():
    """Manually trigger session cleanup."""
    cleanup_old_sessions()
    return jsonify({'success': True, 'message': 'Cleanup completed'})


# ─── MAIN ────────────────────────────────────────────────────────────

if __name__ == '__main__':
    os.makedirs('static', exist_ok=True)
    os.makedirs('static/css', exist_ok=True)
    os.makedirs('static/js', exist_ok=True)
    
    print("=" * 50)
    print("  KDP Automation Suite v2.0")
    print("  Open http://127.0.0.1:5000 in your browser")
    print("=" * 50)
    app.run(debug=True, host='127.0.0.1', port=5000)
