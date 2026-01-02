"""
Amazon KDP Book Cover Creator - Web Application
Flask-based web server for creating book covers
"""

from flask import Flask, render_template, request, jsonify, send_file, send_from_directory
import os
import io
import uuid
from web_cover_generator import WebCoverGenerator, get_paper_types
from kdp_sizes import KDP_SIZES, get_size_names

app = Flask(__name__, static_folder='static', template_folder='static')

# Store generators per session (in production, use proper session management)
generators = {}

def get_generator(session_id):
    """Get or create generator for session"""
    if session_id not in generators:
        generators[session_id] = WebCoverGenerator(dpi=300)
    return generators[session_id]


@app.route('/')
def index():
    """Serve main application page"""
    return send_from_directory('static', 'index.html')


@app.route('/api/kdp-sizes', methods=['GET'])
def get_kdp_sizes():
    """Return all available KDP sizes"""
    sizes = []
    for name, (width, height) in KDP_SIZES.items():
        sizes.append({
            'name': name,
            'width': width,
            'height': height
        })
    return jsonify({
        'sizes': sizes,
        'paper_types': get_paper_types()
    })


@app.route('/api/upload-template', methods=['POST'])
def upload_template():
    """Upload and analyze template image"""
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
            'success': True,
            'session_id': session_id,
            'dimensions': dimensions,
            'message': f"Template loaded: {dimensions['width_px']}×{dimensions['height_px']} px ({dimensions['width_in']}\"×{dimensions['height_in']}\")"
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/upload-front', methods=['POST'])
def upload_front():
    """Upload front cover image"""
    if 'file' not in request.files:
        return jsonify({'error': 'No file provided'}), 400
    
    file = request.files['file']
    session_id = request.form.get('session_id')
    
    if not session_id:
        return jsonify({'error': 'No session ID'}), 400
    
    generator = get_generator(session_id)
    
    try:
        image_bytes = file.read()
        size = generator.set_front_image(image_bytes)
        
        return jsonify({
            'success': True,
            'size': size,
            'message': f"Front cover loaded: {size['width']}×{size['height']} px"
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/upload-back', methods=['POST'])
def upload_back():
    """Upload back cover image"""
    if 'file' not in request.files:
        return jsonify({'error': 'No file provided'}), 400
    
    file = request.files['file']
    session_id = request.form.get('session_id')
    
    if not session_id:
        return jsonify({'error': 'No session ID'}), 400
    
    generator = get_generator(session_id)
    
    try:
        image_bytes = file.read()
        size = generator.set_back_image(image_bytes)
        
        return jsonify({
            'success': True,
            'size': size,
            'message': f"Back cover loaded: {size['width']}×{size['height']} px"
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/generate-preview', methods=['POST'])
def generate_preview():
    """Generate cover preview"""
    data = request.json
    session_id = data.get('session_id')
    
    if not session_id:
        return jsonify({'error': 'No session ID'}), 400
    
    generator = get_generator(session_id)
    
    # Get parameters
    page_width = float(data.get('page_width', 8.5))
    page_height = float(data.get('page_height', 8.5))
    page_count = int(data.get('page_count', 50))
    paper_type = data.get('paper_type', 'White Paper')
    spine_color = data.get('spine_color', '#FFFFFF')
    spine_text = data.get('spine_text', '')
    spine_text_color = data.get('spine_text_color', '#000000')
    
    try:
        # Calculate layout
        layout = generator.calculate_layout_from_template(
            page_width, page_height, page_count, paper_type
        )
        
        # Generate preview
        preview_base64 = generator.generate_preview(
            layout, spine_color, spine_text, spine_text_color
        )
        
        return jsonify({
            'success': True,
            'preview': preview_base64,
            'layout': {
                'full_width_in': layout['full_width_in'],
                'full_height_in': layout['full_height_in'],
                'full_width_px': layout['full_width_px'],
                'full_height_px': layout['full_height_px'],
                'spine_width_in': layout['spine_width_in'],
                'can_have_spine_text': layout['can_have_spine_text']
            }
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/generate-pdf', methods=['POST'])
def generate_pdf():
    """Generate and download high-quality PDF"""
    data = request.json
    session_id = data.get('session_id')
    
    if not session_id:
        return jsonify({'error': 'No session ID'}), 400
    
    generator = get_generator(session_id)
    
    # Get parameters
    page_width = float(data.get('page_width', 8.5))
    page_height = float(data.get('page_height', 8.5))
    page_count = int(data.get('page_count', 50))
    paper_type = data.get('paper_type', 'White Paper')
    spine_color = data.get('spine_color', '#FFFFFF')
    spine_text = data.get('spine_text', '')
    spine_text_color = data.get('spine_text_color', '#000000')
    
    try:
        # Calculate layout
        layout = generator.calculate_layout_from_template(
            page_width, page_height, page_count, paper_type
        )
        
        # Generate PDF bytes
        pdf_bytes = generator.generate_pdf(
            layout, spine_color, spine_text, spine_text_color
        )
        
        # Create filename
        filename = f"kdp_cover_{page_width}x{page_height}_{page_count}pages.pdf"
        
        return send_file(
            io.BytesIO(pdf_bytes),
            mimetype='application/pdf',
            as_attachment=True,
            download_name=filename
        )
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/status', methods=['GET'])
def get_status():
    """Get current status of loaded images"""
    session_id = request.args.get('session_id')
    
    if not session_id:
        return jsonify({'error': 'No session ID'}), 400
    
    generator = get_generator(session_id)
    return jsonify(generator.get_status())


@app.route('/api/clear', methods=['POST'])
def clear_session():
    """Clear all loaded images for session"""
    data = request.json
    session_id = data.get('session_id')
    
    if session_id and session_id in generators:
        generators[session_id].clear()
        return jsonify({'success': True, 'message': 'Session cleared'})
    
    return jsonify({'success': True, 'message': 'Nothing to clear'})


if __name__ == '__main__':
    # Create static directory if it doesn't exist
    os.makedirs('static', exist_ok=True)
    os.makedirs('static/css', exist_ok=True)
    os.makedirs('static/js', exist_ok=True)
    
    print("Starting KDP Book Cover Creator Web Application...")
    print("Open http://127.0.0.1:5000 in your browser")
    app.run(debug=True, host='127.0.0.1', port=5000)
