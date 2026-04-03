from flask import Flask, request, jsonify, send_file
import threading
import uuid
import os
import time
import tempfile
from ai_agent import AIBookAgent
from pdf_generator import PDFGenerator
from kdp_sizes import get_size_dimensions

app = Flask(__name__)

# In-memory job tracking (For local use)
jobs = {}

# Initialize global generators
pdf_gen = PDFGenerator(300)

@app.route('/api/generate', methods=['POST'])
def generate_book():
    data = request.json
    api_key = data.get('api_key')
    prompt = data.get('prompt')
    book_type = data.get('book_type', 'Story Book')
    page_count = int(data.get('page_count', 24))
    size_name = data.get('size_name', '8.5 x 8.5 in')
    
    if not api_key or not prompt:
        return jsonify({"error": "Missing API key or prompt"}), 400
        
    job_id = str(uuid.uuid4())
    jobs[job_id] = {
        "status": "Starting...",
        "progress": 0.0,
        "details": None,
        "pdf_path": None,
        "error": None,
        "completed": False
    }
    
    # Start generation in a background thread
    thread = threading.Thread(target=process_generation, args=(job_id, api_key, prompt, book_type, page_count, size_name))
    thread.start()
    
    return jsonify({"job_id": job_id})

@app.route('/api/status/<job_id>', methods=['GET'])
def get_status(job_id):
    if job_id not in jobs:
        return jsonify({"error": "Job not found"}), 404
    return jsonify(jobs[job_id])

@app.route('/api/download/<job_id>', methods=['GET'])
def download_pdf(job_id):
    if job_id not in jobs or not jobs[job_id]["pdf_path"]:
        return jsonify({"error": "File not ready"}), 404
    
    return send_file(jobs[job_id]["pdf_path"], as_attachment=True)

def process_generation(job_id, api_key, prompt, btype, pages, size_name):
    try:
        agent = AIBookAgent(api_key)
        
        # 1. Listing Details
        jobs[job_id]["status"] = "Generating KDP details..."
        jobs[job_id]["progress"] = 0.1
        details = agent.generate_listing_details(prompt, btype)
        jobs[job_id]["details"] = details
        
        # 2. Story Content
        jobs[job_id]["status"] = "Writing story..."
        jobs[job_id]["progress"] = 0.3
        story_pages = agent.generate_story_content(prompt, btype, pages)
        
        # 3. Image Generation
        image_paths = []
        jobs[job_id]["status"] = "Generating illustrations..."
        img_prompts = agent.generate_image_prompts(prompt, btype, pages)
        
        temp_dir = os.path.join(tempfile.gettempdir(), f"kdp_flutter_{job_id}")
        os.makedirs(temp_dir, exist_ok=True)
        
        for i, p in enumerate(img_prompts):
            jobs[job_id]["status"] = f"Downloading image {i+1}/{pages}..."
            img_path = os.path.join(temp_dir, f"page_{i}.png")
            if agent.download_image(p, img_path, seed=i*10):
                image_paths.append(img_path)
            jobs[job_id]["progress"] = 0.4 + (i/pages * 0.4)
            
        # 4. Assembly
        jobs[job_id]["status"] = "Assembling PDF..."
        w_in, h_in = get_size_dimensions(size_name)
        pdf_out = os.path.join(temp_dir, f"generated_book_{job_id}.pdf")
        
        success, msg = pdf_gen.generate_ai_book(
            pdf_out, w_in, h_in, btype, story_pages, image_paths, 
            progress_callback=lambda c, t, s: update_job_assembly_status(job_id, s)
        )
        
        if success:
            jobs[job_id]["pdf_path"] = pdf_out
            jobs[job_id]["progress"] = 1.0
            jobs[job_id]["status"] = "Complete!"
            jobs[job_id]["completed"] = True
        else:
            jobs[job_id]["error"] = msg
            
    except Exception as e:
        jobs[job_id]["error"] = str(e)
        jobs[job_id]["status"] = "Process error"

def update_job_assembly_status(job_id, status_msg):
    if job_id in jobs:
        jobs[job_id]["status"] = status_msg

if __name__ == '__main__':
    print("API Backend running for KDP Flutter app...")
    app.run(debug=True, host='0.0.0.0', port=5000)
