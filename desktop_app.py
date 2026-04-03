import webview
import threading
import time
import socket
from app import app, PROJECTS_DIR

def get_free_port():
    """Find a random open port so the app doesn't crash if 5000 is taken."""
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.bind(('', 0))
    port = s.getsockname()[1]
    s.close()
    return port

def start_server(port):
    """Start the Flask server bound to the local port."""
    # Run the flask app with Waitress or just standard Flask for the EXE
    app.run(host='127.0.0.1', port=port, debug=False, use_reloader=False)

if __name__ == '__main__':
    # 1. Find a free port
    port = get_free_port()
    
    # 2. Start Flask in the background
    server_thread = threading.Thread(target=start_server, args=(port,), daemon=True)
    server_thread.start()
    
    # Give the server a half second to spin up
    time.sleep(0.5)
    
    # 3. Create the native desktop window using PyWebView
    window = webview.create_window(
        'KDP Automation Studio',
        f'http://127.0.0.1:{port}',
        width=1280,
        height=800,
        min_size=(1024, 600),
        text_select=True
    )
    
    # Start the native window event loop
    webview.start()
