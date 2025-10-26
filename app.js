// Enhanced Smart Grafting App with AI Vision
(function () {
    // Category state and filtering
    let currentCategory = 'vine'; // 'vine' | 'hazelnut'
    let currentModal = null;

    // Font loading
    function loadFonts() {
        const font = new FontFace('Dachi The Lynx', 'url(https://typeface.ge/ka/font/Dachi+The+Lynx)');
        font.load().then(() => {
            document.body.classList.add('font-loaded');
        }).catch(() => {
            document.body.classList.add('font-loading');
        });
    }

    function updateCategoryUI() {
        const isVine = currentCategory === 'vine';
        document.getElementById('catVine').classList.toggle('active', isVine);
        document.getElementById('catVine').setAttribute('aria-selected', String(isVine));
        document.getElementById('catHazel').classList.toggle('active', !isVine);
        document.getElementById('catHazel').setAttribute('aria-selected', String(!isVine));
        
        const title = isVine ? 'ვაზის დამყნობის მეთოდები (Grapevine Grafting)' : 'თხილის დამყნობის მეთოდები (Hazelnut Grafting)';
        document.getElementById('categoryTitle').textContent = title;

        // Smooth transition for tiles
        document.querySelectorAll('.tile').forEach(tile => {
            const tileCat = tile.getAttribute('data-category');
            const isBoth = tileCat === 'both';
            const show = isBoth || tileCat === currentCategory;
            
            if (show) {
                tile.style.display = '';
                tile.style.opacity = '0';
                tile.style.transform = 'translateY(20px)';
                setTimeout(() => {
                    tile.style.transition = 'opacity 0.6s ease, transform 0.6s ease';
                    tile.style.opacity = '1';
                    tile.style.transform = 'translateY(0)';
                }, 50);
            } else {
                tile.style.transition = 'opacity 0.3s ease, transform 0.3s ease';
                tile.style.opacity = '0';
                tile.style.transform = 'translateY(-20px)';
                setTimeout(() => {
                    tile.style.display = 'none';
                }, 300);
            }
        });
    }

    // Category switching
    const catVineBtn = document.getElementById('catVine');
    const catHazelBtn = document.getElementById('catHazel');
    if (catVineBtn && catHazelBtn) {
        catVineBtn.addEventListener('click', () => { 
            currentCategory = 'vine'; 
            updateCategoryUI(); 
        });
        catHazelBtn.addEventListener('click', () => { 
            currentCategory = 'hazelnut'; 
            updateCategoryUI(); 
        });
        updateCategoryUI();
    }

    // Modal handling
    const modal = document.getElementById('modal');
    const modalTitle = document.getElementById('modalTitle');
    const modalSteps = document.getElementById('modalSteps');
    const modalClose = document.getElementById('modalClose');
    const startBtn = document.getElementById('startBtn');

    function openModal(title, steps) {
        if (currentModal) return; // Prevent multiple modals
        
        currentModal = title;
        modalTitle.textContent = `ინსტრუქცია — ${title}`;
        modalSteps.innerHTML = '';
        
        steps.forEach((step, index) => {
            const li = document.createElement('li');
            li.textContent = `${index + 1}. ${step}`;
            modalSteps.appendChild(li);
        });
        
        modal.setAttribute('aria-hidden', 'false');
        document.body.style.overflow = 'hidden';
    }

    function closeModal() {
        if (!currentModal) return;
        
        currentModal = null;
        modal.setAttribute('aria-hidden', 'true');
        document.body.style.overflow = '';
    }

    // Tile click handling
    document.querySelectorAll('.tile').forEach(tile => {
        tile.addEventListener('click', () => {
            const method = tile.getAttribute('data-method') || '';
            const category = tile.getAttribute('data-category');
            
            console.log('Tile clicked:', method, category);
            
            // Special handling for AI Vision
            if (method === 'AI Vision') {
                console.log('Opening AI Vision...');
                openAIVision();
                return;
            }
            
            // Special handling for Splice/Cleft video modal
            if (method === 'ჭრილზე დამყნობა') {
                console.log('Opening Splice/Cleft video modal...');
                openVideoModal();
                return;
            }
            
            let steps;
            try { 
                steps = JSON.parse(tile.getAttribute('data-steps') || '[]'); 
            } catch { 
                steps = ['მეთოდი მომზადებულია.', 'შეასრულეთ ნაბიჯები.', 'შეაფასეთ შედეგი.']; 
            }
            openModal(method, steps);
        });
    });

    // Modal event listeners
    modalClose.addEventListener('click', closeModal);
    modal.addEventListener('click', (e) => { 
        if (e.target.classList.contains('modal-backdrop')) closeModal(); 
    });
    document.addEventListener('keydown', (e) => { 
        if (e.key === 'Escape') closeModal(); 
    });

    // Start button handling
    startBtn.addEventListener('click', () => {
        startBtn.disabled = true;
        startBtn.textContent = 'მზადება…';
        setTimeout(() => { 
            startBtn.disabled = false; 
            startBtn.textContent = 'დაწყება'; 
            closeModal(); 
        }, 900);
    });

    // AI Vision functionality - EXACTLY like Ultralytics live stream
    let annotationController = null;
    let annotationInterval = null;
    let currentObjectURL = null;
    
    function openAIVision() {
        console.log('openAIVision called');
        
        // Create AI Vision modal
        const aiModal = document.createElement('div');
        aiModal.className = 'ai-vision-modal';
        aiModal.innerHTML = `
            <div class="ai-vision-backdrop"></div>
            <div class="ai-vision-container">
                <header class="ai-vision-header">
                    <h2 class="ai-vision-title">AI Vision</h2>
                    <button class="ai-vision-close" aria-label="დახურვა">✕</button>
                </header>
                <div class="ai-vision-content">
                    <div class="ai-vision-loading">
                        <div class="loading-spinner"></div>
                        <p class="loading-text">ბექენდი: შეერთება...</p>
                    </div>
                    <div class="ai-vision-camera" style="display: none;">
                        <video id="cameraVideo" autoplay muted playsinline style="display: none;"></video>
                        <img id="visionFrame" style="width: 100%; height: 80%; object-fit: cover; border-radius: 12px; box-shadow: 0 10px 30px rgba(0,0,0,0.5);">
                        <div class="detection-info">
                            <div class="detection-status">მდგომარეობა: მზადაა</div>
                            <div class="inference-time">გამოცნობა: 0 ms</div>
                        </div>
                    </div>
                    <div class="ai-vision-error" style="display: none;">
                        <div class="error-icon">⚠️</div>
                        <p class="error-text">კამერის წვდომა ვერ მოხერხდა</p>
                        <button class="retry-btn">ხელახლა ცდა</button>
                    </div>
                </div>
            </div>
        `;
        
        document.body.appendChild(aiModal);
        document.body.style.overflow = 'hidden';
        
        console.log('AI Vision modal created and added to DOM');
        
        // Initialize AI Vision
        initializeAIVision(aiModal);
    }
    
    async function initializeAIVision(aiModal) {
        const loading = aiModal.querySelector('.ai-vision-loading');
        const camera = aiModal.querySelector('.ai-vision-camera');
        const error = aiModal.querySelector('.ai-vision-error');
        const loadingText = aiModal.querySelector('.loading-text');
        
        try {
            // Step 1: Check backend health with timeout
            loadingText.textContent = 'ბექენდი: შეერთება...';
            console.log('Checking backend health...');
            
            const healthPromise = fetch('http://localhost:7860/health');
            const healthTimeoutPromise = new Promise((_, reject) => 
                setTimeout(() => reject(new Error('Backend timeout')), 5000)
            );
            
            const healthResponse = await Promise.race([healthPromise, healthTimeoutPromise]);
            if (!healthResponse.ok) {
                throw new Error(`Backend not reachable: ${healthResponse.status}`);
            }
            
            const healthData = await healthResponse.json();
            console.log('Backend health:', healthData);
            
            if (!healthData.ok) {
                throw new Error('Model not loaded on backend');
            }
            
            // Step 2: Start camera with timeout
            loadingText.textContent = 'კამერა იტვირთება...';
            console.log('Starting camera...');
            
            const cameraPromise = navigator.mediaDevices.getUserMedia({ 
                video: { 
                    width: { ideal: 640 }, 
                    height: { ideal: 480 },
                    facingMode: "environment" 
                } 
            });
            const cameraTimeoutPromise = new Promise((_, reject) => 
                setTimeout(() => reject(new Error('Camera timeout')), 8000)
            );
            
            const stream = await Promise.race([cameraPromise, cameraTimeoutPromise]);
            
            const video = aiModal.querySelector('#cameraVideo');
            video.srcObject = stream;
            
            // Wait for video to be ready with timeout
            const videoReadyPromise = new Promise((resolve, reject) => {
                video.addEventListener('loadedmetadata', resolve, { once: true });
                video.addEventListener('error', reject, { once: true });
            });
            const videoTimeoutPromise = new Promise((_, reject) => 
                setTimeout(() => reject(new Error('Video timeout')), 5000)
            );
            
            await Promise.race([videoReadyPromise, videoTimeoutPromise]);
            await video.play();
            
            console.log(`Video size: ${video.videoWidth}x${video.videoHeight}`);
            
            // Show camera and start annotation
            loading.style.display = 'none';
            camera.style.display = 'block';
            
            // Update status to show detection is working
            const statusEl = camera.querySelector('.detection-status');
            statusEl.textContent = 'დეტექცია მუშაობს ✅';
            
            // Start annotation loop - EXACTLY like Ultralytics live stream
            startAnnotationLoop(video, aiModal);
            
        } catch (err) {
            console.error('AI Vision initialization error:', err);
            loading.style.display = 'none';
            error.style.display = 'block';
            
            // Show appropriate Georgian error message
            let errorMessage = 'უცნობი შეცდომა';
            
            if (err.message.includes('Backend timeout') || err.message.includes('Backend not reachable') || err.message.includes('Model not loaded')) {
                errorMessage = 'ბექენდი მიუწვდომელია — გაუშვი server.py.';
            } else if (err.name === 'NotAllowedError') {
                errorMessage = 'კამერაზე წვდომა უარყოფილია — დააჭირე Allow.';
            } else if (err.name === 'NotFoundError') {
                errorMessage = 'კამერა ვერ მოიძებნა — შეაერთე ან აირჩიე სხვა კამერა.';
            } else if (err.message.includes('Camera timeout') || err.message.includes('Video timeout')) {
                errorMessage = 'დაკავშირება დროში ამოიწურა — სცადე ხელახლა.';
            } else if (err.name === 'NotReadableError') {
                errorMessage = 'კამერა უკვე გამოიყენება სხვა აპლიკაციაში.';
            }
            
            error.querySelector('.error-text').textContent = errorMessage;
        }
        
        // Close handlers
        aiModal.querySelector('.ai-vision-close').addEventListener('click', () => {
            closeAIVision(aiModal);
        });
        
        aiModal.querySelector('.ai-vision-backdrop').addEventListener('click', () => {
            closeAIVision(aiModal);
        });
        
        aiModal.querySelector('.retry-btn').addEventListener('click', () => {
            console.log('Retry button clicked - reinitializing AI Vision');
            error.style.display = 'none';
            loading.style.display = 'block';
            initializeAIVision(aiModal);
        });
    }
    
    function startAnnotationLoop(video, modal) {
        const statusEl = modal.querySelector('.detection-status');
        const timeEl = modal.querySelector('.inference-time');
        const visionFrame = modal.querySelector('#visionFrame');
        
           let isAnnotating = false;
           let inferenceTimes = [];
           let lastDetectionTime = 0;
           let detectionPersistence = 2500; // 2.5 seconds persistence
           
           // Frame stability variables
           let lastStableBoxes = [];
           let frameStabilityCounter = 0;
           const FRAME_STABILITY_THRESHOLD = 3; // Require 3 consistent frames before updating
        
        // Create abort controller for this session
        annotationController = new AbortController();
        
        // Annotation loop every ~33ms for 30 FPS real-time updates
        annotationInterval = setInterval(async () => {
            if (isAnnotating) return; // Skip if previous request still pending
            
            try {
                isAnnotating = true;
                statusEl.textContent = 'მდგომარეობა: ანალიზი...';
                
                // Capture frame from video
                const tempCanvas = document.createElement('canvas');
                const tempCtx = tempCanvas.getContext('2d');
                tempCanvas.width = video.videoWidth;
                tempCanvas.height = video.videoHeight;
                tempCtx.drawImage(video, 0, 0);
                
                // Convert to blob
                const blob = await new Promise(resolve => {
                    tempCanvas.toBlob(resolve, 'image/jpeg', 0.65);
                });
                
                // Send to backend for annotation
                const formData = new FormData();
                formData.append('file', blob, 'frame.jpg');
                
                console.log('Sending frame to /annotate endpoint...');
                const response = await fetch('http://localhost:7860/annotate', {
                    method: 'POST',
                    body: formData,
                    signal: annotationController.signal
                });
                
                console.log('Annotation response:', response.status);
                
                if (response.ok) {
                    // Get annotated JPEG from backend
                    const annotatedBlob = await response.blob();
                    
                    // Update inference time
                    const inferenceTime = parseFloat(response.headers.get('X-Inference-Time') || '0') * 1000;
                    if (inferenceTime > 0) {
                        inferenceTimes.push(inferenceTime);
                        if (inferenceTimes.length > 10) inferenceTimes.shift();
                        const avgTime = inferenceTimes.reduce((a, b) => a + b, 0) / inferenceTimes.length;
                        timeEl.textContent = `გამოცნობა: ${avgTime.toFixed(0)} ms`;
                    }
                    
                    // Clean up previous object URL
                    if (currentObjectURL) {
                        URL.revokeObjectURL(currentObjectURL);
                    }
                    
                    // Create new object URL and display annotated frame
                    currentObjectURL = URL.createObjectURL(annotatedBlob);
                    
                    // Add polished fade-in animation for new detections
                    visionFrame.classList.remove('fade-out');
                    visionFrame.classList.add('fade-in');
                    visionFrame.src = currentObjectURL;
                    
                    // Update detection status
                    lastDetectionTime = Date.now();
                    statusEl.textContent = 'დეტექცია მუშაობს ✅';
                    console.log('Stable green detection frame displayed with smooth Georgian text');
                } else {
                    const errorText = await response.text();
                    console.error('Annotation failed:', response.status, errorText);
                    throw new Error(`Annotation failed: ${response.status}`);
                }
                
            } catch (error) {
                if (error.name !== 'AbortError') {
                    console.error('Annotation error:', error);
                    statusEl.textContent = 'მდგომარეობა: შეცდომა';
                }
            } finally {
                isAnnotating = false;
            }
           }, 500); // 2 FPS slower updates for stable detection frames
        
        // Store interval for cleanup
        modal.annotationInterval = annotationInterval;
    }
    
    function closeAIVision(modal) {
        // Stop annotation controller
        if (annotationController) {
            annotationController.abort();
            annotationController = null;
        }
        
        // Stop video stream
        const video = modal.querySelector('#cameraVideo');
        if (video.srcObject) {
            video.srcObject.getTracks().forEach(track => track.stop());
        }
        
        // Clear intervals
        if (modal.annotationInterval) {
            clearInterval(modal.annotationInterval);
        }
        
        // Clean up object URL
        if (currentObjectURL) {
            URL.revokeObjectURL(currentObjectURL);
            currentObjectURL = null;
        }
        
        // Remove modal
        document.body.removeChild(modal);
        document.body.style.overflow = '';
    }

    // Debug button
    document.getElementById('debugAI').addEventListener('click', () => {
        console.log('Debug button clicked - opening AI Vision');
        openAIVision();
    });

    // Initialize app
    loadFonts();
    
    // Toast notifications
    function showToast(message, type = 'info') {
        const toast = document.createElement('div');
        toast.className = `toast toast-${type}`;
        toast.textContent = message;
        toast.style.cssText = `
            position: fixed;
            top: 20px;
            right: 20px;
            background: var(--glass-strong);
            color: var(--text);
            padding: 12px 20px;
            border-radius: var(--radius);
            backdrop-filter: blur(10px);
            z-index: 1000;
            transform: translateX(100%);
            transition: transform 0.3s ease;
        `;
        
        document.body.appendChild(toast);
        
        setTimeout(() => {
            toast.style.transform = 'translateX(0)';
        }, 100);
        
        setTimeout(() => {
            toast.style.transform = 'translateX(100%)';
            setTimeout(() => {
                document.body.removeChild(toast);
            }, 300);
        }, 3000);
    }

    // Video Modal Functions
    function openVideoModal() {
        const videoModal = document.getElementById('videoModal');
        const video = document.getElementById('instructionVideo');
        
        if (videoModal && video) {
            videoModal.classList.add('show');
            document.body.style.overflow = 'hidden';
            
            // Start video playback with fade-in
            video.style.opacity = '0';
            video.play().then(() => {
                video.style.transition = 'opacity 0.5s ease-in-out';
                video.style.opacity = '1';
            }).catch(err => {
                console.error('Video playback failed:', err);
                showToast('ვიდეოს გაშვება ვერ მოხერხდა');
            });
        }
    }

    function closeVideoModal() {
        const videoModal = document.getElementById('videoModal');
        const video = document.getElementById('instructionVideo');
        
        if (videoModal && video) {
            videoModal.classList.remove('show');
            document.body.style.overflow = '';
            
            // Pause video and reset
            video.pause();
            video.currentTime = 0;
        }
    }

    // Initialize video modal event listeners
    function initializeVideoModal() {
        const videoModal = document.getElementById('videoModal');
        const videoModalClose = document.getElementById('videoModalClose');
        const videoModalBackdrop = document.querySelector('.video-modal-backdrop');
        
        if (videoModalClose) {
            videoModalClose.addEventListener('click', closeVideoModal);
        }
        
        if (videoModalBackdrop) {
            videoModalBackdrop.addEventListener('click', closeVideoModal);
        }
        
        // ESC key to close
        document.addEventListener('keydown', (e) => {
            if (e.key === 'Escape' && videoModal.classList.contains('show')) {
                closeVideoModal();
            }
        });
    }

    // Initialize video modal
    initializeVideoModal();

})();
  
  
  