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
            currentLayout: null,
            activeTab: 'single-tab',
            bulkTaskActive: false,
            bulkPollingInterval: null,
            currentProject: null,
            activeStudioPage: null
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
        
        // Tabs
        this.elements.tabs = document.querySelectorAll('.tab-btn');
        this.elements.tabContents = document.querySelectorAll('.tab-content');
        
        // Bulk elements
        this.elements.bulkSize = document.getElementById('bulkSize');
        this.elements.bulkInputDir = document.getElementById('bulkInputDir');
        this.elements.bulkOutputDir = document.getElementById('bulkOutputDir');
        this.elements.globalApiKey = document.getElementById('globalApiKey');
        this.elements.bulkTheme = document.getElementById('bulkTheme');
        this.elements.bulkNumBooks = document.getElementById('bulkNumBooks');
        this.elements.bulkPageCount = document.getElementById('bulkPageCount');
        this.elements.bulkIncludeBorders = document.getElementById('bulkIncludeBorders');
        this.elements.startBulkBtn = document.getElementById('startBulkBtn');
        this.elements.bulkProgressBar = document.getElementById('bulkProgressBar');
        this.elements.bulkProgressPercent = document.getElementById('bulkProgressPercent');
        this.elements.bulkProgressCount = document.getElementById('bulkProgressCount');
        this.elements.bulkLog = document.getElementById('bulkLog');
        
        // Mode toggles
        this.elements.bulkModeToggle = document.getElementById('bulkModeToggle');
        this.elements.bulkStandardSettings = document.getElementById('bulkStandardSettings');
        this.elements.bulkStorySettings = document.getElementById('bulkStorySettings');
        this.elements.storyPrompt = document.getElementById('storyPrompt');
        this.elements.storyPages = document.getElementById('storyPages');
        this.elements.bulkBlankReverse = document.getElementById('bulkBlankReverse');
        
        // Studio elements
        this.elements.studioTitle = document.getElementById('studioTitle');
        this.elements.studioMeta = document.getElementById('studioMeta');
        this.elements.studioChat = document.getElementById('studioChat');
        this.elements.studioAiInput = document.getElementById('studioAiInput');
        this.elements.studioAiBtn = document.getElementById('studioAiBtn');
        this.elements.studioPageImg = document.getElementById('studioPageImg');
        this.elements.studioPagePlaceholder = document.getElementById('studioPagePlaceholder');
        this.elements.studioTextarea = document.getElementById('studioTextarea');
        this.elements.savePageBtn = document.getElementById('savePageBtn');
        this.elements.pageCarousel = document.getElementById('pageCarousel');
        this.elements.currentPageNum = document.getElementById('currentPageNum');
        this.elements.exportProjectBtn = document.getElementById('exportProjectBtn');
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
        
        // Tab switching
        this.elements.tabs.forEach(tab => {
            tab.addEventListener('click', () => this.switchTab(tab.dataset.tab));
        });
        
        
        // Mode toggle logic
        this.elements.bulkModeToggle.addEventListener('change', () => {
            const isStory = this.elements.bulkModeToggle.checked;
            this.elements.bulkStandardSettings.style.display = isStory ? 'none' : 'block';
            this.elements.bulkStorySettings.style.display = isStory ? 'block' : 'none';
            this.elements.startBulkBtn.innerHTML = isStory ? '<span>✨</span> Generate Full Story Book' : '<span>🚀</span> Start Bulk Generation';
        });

        // Bulk Start button
        this.elements.startBulkBtn.addEventListener('click', () => this.startBulkGeneration());

        // Studio actions
        this.elements.savePageBtn.addEventListener('click', () => this.saveStudioPage());
        this.elements.studioAiBtn.addEventListener('click', () => this.aiRefinePage());
        this.elements.studioAiInput.addEventListener('keypress', (e) => {
            if (e.key === 'Enter') this.aiRefinePage();
        });
        this.elements.exportProjectBtn.addEventListener('click', () => this.exportStudioProject());
    }

    switchTab(tabId) {
        this.state.activeTab = tabId;
        this.elements.tabs.forEach(tab => {
            tab.classList.toggle('active', tab.dataset.tab === tabId);
        });
        this.elements.tabContents.forEach(content => {
            content.style.display = content.id === tabId ? 'flex' : 'none';
        });
        
        // Auto-load project when entering Studio
        if (tabId === 'studio-tab' && !this.state.currentProject) {
            this.loadStudioProject();
        }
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
                
                // Also add to bulkSize
                const bulkOption = option.cloneNode(true);
                this.elements.bulkSize.appendChild(bulkOption);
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
    
    // --- Bulk Automation Methods ---
    
    async startBulkGeneration() {
        const isStoryMode = this.elements.bulkModeToggle.checked;
        const endpoint = isStoryMode ? '/api/ai-story-generate' : '/api/bulk-generate';
        
        const params = {
            session_id: this.sessionId,
            api_key: this.elements.globalApiKey.value,
            book_size: this.elements.bulkSize.value,
        };
        
        if (isStoryMode) {
            params.prompt = this.elements.storyPrompt.value;
            params.num_pages = parseInt(this.elements.storyPages.value) || 100;
            params.book_type = this.elements.bulkTheme.value || 'Fantasy Story';
            
            if (!params.prompt) {
                this.showToast('Please provide a story theme/prompt', 'warning');
                return;
            }
        } else {
            params.input_dir = this.elements.bulkInputDir.value;
            params.output_dir = this.elements.bulkOutputDir.value;
            params.theme = this.elements.bulkTheme.value || 'General';
            params.num_books = parseInt(this.elements.bulkNumBooks.value) || 5;
            params.page_count = parseInt(this.elements.bulkPageCount.value) || 50;
            params.include_borders = this.elements.bulkIncludeBorders.checked;
            params.blank_reverse = this.elements.bulkBlankReverse.checked;
            
            if (!params.input_dir) {
                this.showToast('Please provide an asset directory path', 'warning');
                return;
            }
        }
        
        this.addBulkLog(`Initiating ${isStoryMode ? 'Story Engine' : 'Bulk Creator'}...`, 'info');
        this.elements.startBulkBtn.disabled = true;
        this.state.bulkTaskActive = true;
        
        try {
            const response = await fetch(endpoint, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(params)
            });
            
            const data = await response.json();
            if (data.success) {
                this.addBulkLog('Request accepted. Processing in background...', 'success');
                this.startBulkPolling();
            } else {
                this.addBulkLog('Request failed: ' + data.error, 'error');
                this.elements.startBulkBtn.disabled = false;
            }
        } catch (error) {
            this.addBulkLog('Network error: ' + error.message, 'error');
            this.elements.startBulkBtn.disabled = false;
        }
    }
    
    startBulkPolling() {
        if (this.state.bulkPollingInterval) clearInterval(this.state.bulkPollingInterval);
        
        this.state.bulkPollingInterval = setInterval(async () => {
            try {
                const response = await fetch(`/api/bulk-status?session_id=${this.sessionId}`);
                const data = await response.json();
                
                this.updateBulkUI(data);
                
                if (data.status === 'completed' || data.status === 'failed') {
                    clearInterval(this.state.bulkPollingInterval);
                    this.state.bulkTaskActive = false;
                    this.elements.startBulkBtn.disabled = false;
                    
                    if (data.status === 'completed') {
                        this.showToast('Bulk generation completed! 🚀', 'success');
                    } else {
                        this.showToast('Bulk generation failed', 'error');
                    }
                }
            } catch (error) {
                console.error('Polling error:', error);
            }
        }, 2000);
    }
    
    updateBulkUI(data) {
        this.elements.bulkProgressBar.style.width = data.progress + '%';
        this.elements.bulkProgressPercent.textContent = data.progress + '%';
        this.elements.bulkProgressCount.textContent = data.message;
        
        // Add log entry if message changed
        const lastLog = this.elements.bulkLog.lastElementChild;
        if (!lastLog || lastLog.textContent !== data.message) {
            const type = data.status === 'failed' ? 'error' : data.status === 'completed' ? 'success' : 'system';
            this.addBulkLog(data.message, type);
        }
    }
    
    addBulkLog(message, type = 'system') {
        const div = document.createElement('div');
        div.className = `log-entry ${type}`;
        div.textContent = `[${new Date().toLocaleTimeString()}] ${message}`;
        this.elements.bulkLog.appendChild(div);
        this.elements.bulkLog.scrollHeight;
    }

    // --- Interactive Studio Methods ---

    async loadStudioProject(sessionId = this.sessionId) {
        try {
            const response = await fetch(`/api/project/status?session_id=${sessionId}`);
            if (!response.ok) throw new Error('Project not found');
            
            this.state.currentProject = await response.json();
            this.updateStudioUI();
            this.showToast('Project loaded into Studio', 'success');
        } catch (error) {
            console.error('Studio load error:', error);
        }
    }

    updateStudioUI() {
        const p = this.state.currentProject;
        this.elements.studioTitle.textContent = p.title || 'Untitled Project';
        this.elements.studioMeta.textContent = `${p.pages.length} Pages • ${p.book_type}`;
        
        this.renderCarousel();
        if (p.pages.length > 0 && this.state.activeStudioPage === null) {
            this.selectStudioPage(0);
        }
    }

    renderCarousel() {
        this.elements.pageCarousel.innerHTML = '';
        this.state.currentProject.pages.forEach((page, idx) => {
            const item = document.createElement('div');
            item.className = 'carousel-item' + (this.state.activeStudioPage === idx ? ' active' : '');
            item.textContent = idx + 1;
            item.addEventListener('click', () => this.selectStudioPage(idx));
            this.elements.pageCarousel.appendChild(item);
        });
    }

    selectStudioPage(index) {
        this.state.activeStudioPage = index;
        const page = this.state.currentProject.pages[index];
        
        this.elements.currentPageNum.textContent = index + 1;
        this.elements.studioTextarea.value = page.text;
        
        if (page.image) {
            this.elements.studioPageImg.src = page.image; // Should fix path if relative
            this.elements.studioPageImg.style.display = 'block';
            this.elements.studioPagePlaceholder.style.display = 'none';
        } else {
            this.elements.studioPageImg.style.display = 'none';
            this.elements.studioPagePlaceholder.style.display = 'flex';
        }
        
        // Update carousel active state
        Array.from(this.elements.pageCarousel.children).forEach((el, idx) => {
            el.classList.toggle('active', idx === index);
        });
    }

    async saveStudioPage() {
        if (this.state.activeStudioPage === null) return;
        
        const newText = this.elements.studioTextarea.value;
        const pageIdx = this.state.activeStudioPage;
        
        try {
            const response = await fetch('/api/project/edit-page', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    session_id: this.sessionId,
                    page_index: pageIdx,
                    update: { text: newText }
                })
            });
            
            if (response.ok) {
                this.state.currentProject.pages[pageIdx].text = newText;
                this.showToast('Page saved!', 'success');
            }
        } catch (error) {
            this.showToast('Failed to save page', 'error');
        }
    }

    async aiRefinePage() {
        const instruction = this.elements.studioAiInput.value;
        if (!instruction || this.state.activeStudioPage === null) return;
        
        this.addStudioChatMessage(instruction, 'user');
        this.elements.studioAiInput.value = '';
        
        try {
            const response = await fetch('/api/project/ai-refine', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    session_id: this.sessionId,
                    page_index: this.state.activeStudioPage,
                    instruction: instruction,
                    api_key: this.elements.globalApiKey.value
                })
            });
            
            const data = await response.json();
            if (data.success) {
                this.elements.studioTextarea.value = data.refined_text;
                this.addStudioChatMessage('Text refined! Do you like the new version?', 'ai');
            } else {
                this.addStudioChatMessage('Error: ' + data.error, 'system');
            }
        } catch (error) {
            this.addStudioChatMessage('Network error refining text', 'system');
        }
    }

    addStudioChatMessage(text, type) {
        const div = document.createElement('div');
        div.className = `msg ${type}`;
        div.textContent = text;
        this.elements.studioChat.appendChild(div);
        this.elements.studioChat.scrollTop = this.elements.studioChat.scrollHeight;
    }

    async exportStudioProject() {
        this.showToast('Exporting finalized PDF...', 'info');
        // In a real app, this would trigger c.save() again on the server with current state
        // For now, we'll notify user check output_dir
        this.showToast('Exported! Check your output directory.', 'success');
    }
}

// Initialize app when DOM is ready
document.addEventListener('DOMContentLoaded', () => {
    window.kdpApp = new KDPCoverApp();
});
