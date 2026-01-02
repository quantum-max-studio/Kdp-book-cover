/**
 * KDP Book Cover Creator - Main Application JavaScript
 * Handles file uploads, API calls, preview updates, and PDF generation
 */

class KDPCoverApp {
    constructor() {
        // Session management
        this.sessionId = this.generateSessionId();
        
        // State
        this.state = {
            templateLoaded: false,
            frontLoaded: false,
            backLoaded: false,
            templateDimensions: null,
            currentLayout: null
        };
        
        // DOM Elements
        this.elements = {};
        
        // Initialize
        this.init();
    }
    
    generateSessionId() {
        return 'session_' + Date.now() + '_' + Math.random().toString(36).substr(2, 9);
    }
    
    async init() {
        this.cacheElements();
        this.bindEvents();
        await this.loadKDPSizes();
        this.updateUI();
    }
    
    cacheElements() {
        // Upload zones
        this.elements.templateZone = document.getElementById('templateZone');
        this.elements.templateInput = document.getElementById('templateInput');
        this.elements.templateStatus = document.getElementById('templateStatus');
        
        this.elements.frontZone = document.getElementById('frontZone');
        this.elements.frontInput = document.getElementById('frontInput');
        this.elements.frontStatus = document.getElementById('frontStatus');
        
        this.elements.backZone = document.getElementById('backZone');
        this.elements.backInput = document.getElementById('backInput');
        this.elements.backStatus = document.getElementById('backStatus');
        
        // Spine settings
        this.elements.spineColor = document.getElementById('spineColor');
        this.elements.spineColorHex = document.getElementById('spineColorHex');
        this.elements.spineText = document.getElementById('spineText');
        this.elements.spineTextColor = document.getElementById('spineTextColor');
        this.elements.spineTextColorHex = document.getElementById('spineTextColorHex');
        this.elements.spineWarning = document.getElementById('spineWarning');
        
        // Book settings
        this.elements.bookSize = document.getElementById('bookSize');
        this.elements.pageWidth = document.getElementById('pageWidth');
        this.elements.pageHeight = document.getElementById('pageHeight');
        this.elements.pageCount = document.getElementById('pageCount');
        this.elements.paperType = document.getElementById('paperType');
        
        // Preview
        this.elements.previewImage = document.getElementById('previewImage');
        this.elements.previewPlaceholder = document.querySelector('.preview-placeholder');
        this.elements.coverSize = document.getElementById('coverSize');
        this.elements.spineWidth = document.getElementById('spineWidth');
        
        // Actions
        this.elements.downloadBtn = document.getElementById('downloadBtn');
        this.elements.clearBtn = document.getElementById('clearBtn');
        
        // Loading
        this.elements.loadingOverlay = document.getElementById('loadingOverlay');
        this.elements.loadingText = document.getElementById('loadingText');
        
        // Toast
        this.elements.toastContainer = document.getElementById('toastContainer');
    }
    
    bindEvents() {
        // Template upload
        this.setupUploadZone(
            this.elements.templateZone,
            this.elements.templateInput,
            (file) => this.uploadTemplate(file)
        );
        
        // Front cover upload
        this.setupUploadZone(
            this.elements.frontZone,
            this.elements.frontInput,
            (file) => this.uploadFront(file)
        );
        
        // Back cover upload
        this.setupUploadZone(
            this.elements.backZone,
            this.elements.backInput,
            (file) => this.uploadBack(file)
        );
        
        // Color inputs sync
        this.elements.spineColor.addEventListener('input', (e) => {
            this.elements.spineColorHex.value = e.target.value.toUpperCase();
            this.debouncePreview();
        });
        
        this.elements.spineColorHex.addEventListener('input', (e) => {
            const hex = this.validateHex(e.target.value);
            if (hex) {
                this.elements.spineColor.value = hex;
                this.debouncePreview();
            }
        });
        
        this.elements.spineTextColor.addEventListener('input', (e) => {
            this.elements.spineTextColorHex.value = e.target.value.toUpperCase();
            this.debouncePreview();
        });
        
        this.elements.spineTextColorHex.addEventListener('input', (e) => {
            const hex = this.validateHex(e.target.value);
            if (hex) {
                this.elements.spineTextColor.value = hex;
                this.debouncePreview();
            }
        });
        
        // Spine text
        this.elements.spineText.addEventListener('input', () => this.debouncePreview());
        
        // Book settings
        this.elements.bookSize.addEventListener('change', (e) => {
            const option = e.target.options[e.target.selectedIndex];
            if (option.dataset.width && option.dataset.height) {
                this.elements.pageWidth.value = option.dataset.width;
                this.elements.pageHeight.value = option.dataset.height;
                this.debouncePreview();
            }
        });
        
        this.elements.pageWidth.addEventListener('change', () => this.debouncePreview());
        this.elements.pageHeight.addEventListener('change', () => this.debouncePreview());
        this.elements.pageCount.addEventListener('change', () => this.debouncePreview());
        this.elements.paperType.addEventListener('change', () => this.debouncePreview());
        
        // Download button
        this.elements.downloadBtn.addEventListener('click', () => this.downloadPDF());
        
        // Clear button
        this.elements.clearBtn.addEventListener('click', () => this.clearAll());
    }
    
    setupUploadZone(zone, input, callback) {
        // Click to browse
        zone.addEventListener('click', () => input.click());
        
        // File input change
        input.addEventListener('change', (e) => {
            if (e.target.files.length > 0) {
                callback(e.target.files[0]);
            }
        });
        
        // Drag and drop
        zone.addEventListener('dragover', (e) => {
            e.preventDefault();
            zone.classList.add('drag-over');
        });
        
        zone.addEventListener('dragleave', (e) => {
            e.preventDefault();
            zone.classList.remove('drag-over');
        });
        
        zone.addEventListener('drop', (e) => {
            e.preventDefault();
            zone.classList.remove('drag-over');
            
            if (e.dataTransfer.files.length > 0) {
                const file = e.dataTransfer.files[0];
                if (file.type.startsWith('image/')) {
                    callback(file);
                } else {
                    this.showToast('Please upload an image file', 'error');
                }
            }
        });
    }
    
    validateHex(value) {
        const hex = value.replace('#', '');
        if (/^[0-9A-Fa-f]{6}$/.test(hex)) {
            return '#' + hex.toUpperCase();
        }
        return null;
    }
    
    async loadKDPSizes() {
        try {
            const response = await fetch('/api/kdp-sizes');
            const data = await response.json();
            
            // Populate book sizes dropdown
            this.elements.bookSize.innerHTML = '<option value="">Custom Size</option>';
            data.sizes.forEach(size => {
                const option = document.createElement('option');
                option.value = size.name;
                option.textContent = size.name;
                option.dataset.width = size.width;
                option.dataset.height = size.height;
                this.elements.bookSize.appendChild(option);
            });
            
            // Select default 8.5 x 8.5
            const defaultOption = Array.from(this.elements.bookSize.options)
                .find(opt => opt.value.includes('8.5 x 8.5'));
            if (defaultOption) {
                defaultOption.selected = true;
            }
            
            // Populate paper types dropdown
            this.elements.paperType.innerHTML = '';
            data.paper_types.forEach(type => {
                const option = document.createElement('option');
                option.value = type;
                option.textContent = type;
                this.elements.paperType.appendChild(option);
            });
            
        } catch (error) {
            console.error('Failed to load KDP sizes:', error);
            this.showToast('Failed to load KDP sizes', 'error');
        }
    }
    
    async uploadTemplate(file) {
        this.showLoading('Analyzing template...');
        
        const formData = new FormData();
        formData.append('file', file);
        formData.append('session_id', this.sessionId);
        
        try {
            const response = await fetch('/api/upload-template', {
                method: 'POST',
                body: formData
            });
            
            const data = await response.json();
            
            if (data.success) {
                this.state.templateLoaded = true;
                this.state.templateDimensions = data.dimensions;
                
                this.updateUploadStatus(
                    this.elements.templateStatus,
                    `✅ ${data.dimensions.width_px}×${data.dimensions.height_px} px`,
                    'success'
                );
                this.elements.templateZone.classList.add('uploaded');
                
                this.showToast(data.message, 'success');
                this.updateUI();
                this.generatePreview();
            } else {
                this.showToast(data.error, 'error');
            }
        } catch (error) {
            console.error('Template upload error:', error);
            this.showToast('Failed to upload template', 'error');
        } finally {
            this.hideLoading();
        }
    }
    
    async uploadFront(file) {
        this.showLoading('Uploading front cover...');
        
        const formData = new FormData();
        formData.append('file', file);
        formData.append('session_id', this.sessionId);
        
        try {
            const response = await fetch('/api/upload-front', {
                method: 'POST',
                body: formData
            });
            
            const data = await response.json();
            
            if (data.success) {
                this.state.frontLoaded = true;
                
                this.updateUploadStatus(
                    this.elements.frontStatus,
                    `✅ ${data.size.width}×${data.size.height} px`,
                    'success'
                );
                this.elements.frontZone.classList.add('uploaded');
                
                this.showToast(data.message, 'success');
                this.updateUI();
                this.generatePreview();
            } else {
                this.showToast(data.error, 'error');
            }
        } catch (error) {
            console.error('Front upload error:', error);
            this.showToast('Failed to upload front cover', 'error');
        } finally {
            this.hideLoading();
        }
    }
    
    async uploadBack(file) {
        this.showLoading('Uploading back cover...');
        
        const formData = new FormData();
        formData.append('file', file);
        formData.append('session_id', this.sessionId);
        
        try {
            const response = await fetch('/api/upload-back', {
                method: 'POST',
                body: formData
            });
            
            const data = await response.json();
            
            if (data.success) {
                this.state.backLoaded = true;
                
                this.updateUploadStatus(
                    this.elements.backStatus,
                    `✅ ${data.size.width}×${data.size.height} px`,
                    'success'
                );
                this.elements.backZone.classList.add('uploaded');
                
                this.showToast(data.message, 'success');
                this.updateUI();
                this.generatePreview();
            } else {
                this.showToast(data.error, 'error');
            }
        } catch (error) {
            console.error('Back upload error:', error);
            this.showToast('Failed to upload back cover', 'error');
        } finally {
            this.hideLoading();
        }
    }
    
    updateUploadStatus(element, text, type = '') {
        element.innerHTML = `
            <span class="status-icon">${type === 'success' ? '✅' : type === 'error' ? '❌' : '⏳'}</span>
            <span class="status-text">${text}</span>
        `;
        element.className = 'upload-status ' + type;
    }
    
    debouncePreview() {
        clearTimeout(this.previewTimeout);
        this.previewTimeout = setTimeout(() => this.generatePreview(), 300);
    }
    
    async generatePreview() {
        // Only generate if we have at least one image
        if (!this.state.frontLoaded && !this.state.backLoaded) {
            return;
        }
        
        const params = {
            session_id: this.sessionId,
            page_width: parseFloat(this.elements.pageWidth.value) || 8.5,
            page_height: parseFloat(this.elements.pageHeight.value) || 8.5,
            page_count: parseInt(this.elements.pageCount.value) || 50,
            paper_type: this.elements.paperType.value || 'White Paper',
            spine_color: this.elements.spineColor.value,
            spine_text: this.elements.spineText.value,
            spine_text_color: this.elements.spineTextColor.value
        };
        
        try {
            const response = await fetch('/api/generate-preview', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify(params)
            });
            
            const data = await response.json();
            
            if (data.success) {
                // Update preview image
                this.elements.previewImage.src = 'data:image/png;base64,' + data.preview;
                this.elements.previewImage.style.display = 'block';
                this.elements.previewPlaceholder.style.display = 'none';
                
                // Update layout info
                this.state.currentLayout = data.layout;
                this.elements.coverSize.textContent = 
                    `${data.layout.full_width_in.toFixed(2)}" × ${data.layout.full_height_in.toFixed(2)}"`;
                this.elements.spineWidth.textContent = 
                    `${data.layout.spine_width_in.toFixed(3)}"`;
                
                // Show/hide spine warning
                this.elements.spineWarning.style.display = 
                    data.layout.can_have_spine_text ? 'none' : 'block';
                
            } else {
                console.error('Preview generation error:', data.error);
            }
        } catch (error) {
            console.error('Preview generation error:', error);
        }
    }
    
    async downloadPDF() {
        if (!this.state.frontLoaded && !this.state.backLoaded) {
            this.showToast('Please upload at least one cover image', 'warning');
            return;
        }
        
        this.showLoading('Generating high-quality PDF...');
        
        const params = {
            session_id: this.sessionId,
            page_width: parseFloat(this.elements.pageWidth.value) || 8.5,
            page_height: parseFloat(this.elements.pageHeight.value) || 8.5,
            page_count: parseInt(this.elements.pageCount.value) || 50,
            paper_type: this.elements.paperType.value || 'White Paper',
            spine_color: this.elements.spineColor.value,
            spine_text: this.elements.spineText.value,
            spine_text_color: this.elements.spineTextColor.value
        };
        
        try {
            const response = await fetch('/api/generate-pdf', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify(params)
            });
            
            if (response.ok) {
                // Get filename from header or generate one
                const contentDisposition = response.headers.get('Content-Disposition');
                let filename = 'kdp_cover.pdf';
                if (contentDisposition) {
                    const match = contentDisposition.match(/filename="?(.+?)"?$/);
                    if (match) filename = match[1];
                }
                
                // Download the file
                const blob = await response.blob();
                const url = window.URL.createObjectURL(blob);
                const a = document.createElement('a');
                a.href = url;
                a.download = filename;
                document.body.appendChild(a);
                a.click();
                window.URL.revokeObjectURL(url);
                a.remove();
                
                this.showToast('PDF downloaded successfully! 🎉', 'success');
            } else {
                const data = await response.json();
                this.showToast(data.error || 'Failed to generate PDF', 'error');
            }
        } catch (error) {
            console.error('PDF generation error:', error);
            this.showToast('Failed to generate PDF', 'error');
        } finally {
            this.hideLoading();
        }
    }
    
    async clearAll() {
        try {
            await fetch('/api/clear', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify({ session_id: this.sessionId })
            });
        } catch (error) {
            console.error('Clear error:', error);
        }
        
        // Reset state
        this.state = {
            templateLoaded: false,
            frontLoaded: false,
            backLoaded: false,
            templateDimensions: null,
            currentLayout: null
        };
        
        // Reset UI
        this.elements.templateZone.classList.remove('uploaded');
        this.elements.frontZone.classList.remove('uploaded');
        this.elements.backZone.classList.remove('uploaded');
        
        this.updateUploadStatus(this.elements.templateStatus, 'No template loaded');
        this.updateUploadStatus(this.elements.frontStatus, 'No image loaded');
        this.updateUploadStatus(this.elements.backStatus, 'No image loaded');
        
        this.elements.previewImage.style.display = 'none';
        this.elements.previewPlaceholder.style.display = 'flex';
        
        this.elements.coverSize.textContent = '--';
        this.elements.spineWidth.textContent = '--';
        
        // Reset file inputs
        this.elements.templateInput.value = '';
        this.elements.frontInput.value = '';
        this.elements.backInput.value = '';
        
        this.updateUI();
        this.showToast('All cleared', 'success');
    }
    
    updateUI() {
        // Enable/disable download button
        const canDownload = this.state.frontLoaded || this.state.backLoaded;
        this.elements.downloadBtn.disabled = !canDownload;
    }
    
    showLoading(text = 'Processing...') {
        this.elements.loadingText.textContent = text;
        this.elements.loadingOverlay.style.display = 'flex';
    }
    
    hideLoading() {
        this.elements.loadingOverlay.style.display = 'none';
    }
    
    showToast(message, type = 'info') {
        const toast = document.createElement('div');
        toast.className = `toast ${type}`;
        toast.textContent = message;
        
        this.elements.toastContainer.appendChild(toast);
        
        // Auto remove after 4 seconds
        setTimeout(() => {
            toast.style.animation = 'slideIn 0.3s ease reverse';
            setTimeout(() => toast.remove(), 300);
        }, 4000);
    }
}

// Initialize app when DOM is ready
document.addEventListener('DOMContentLoaded', () => {
    window.kdpApp = new KDPCoverApp();
});
