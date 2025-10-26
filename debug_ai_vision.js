// Debug version of AI Vision functionality
console.log('Debug AI Vision script loaded');

// Wait for DOM to be ready
document.addEventListener('DOMContentLoaded', function() {
    console.log('DOM loaded, initializing AI Vision debug...');
    
    // Find AI Vision elements
    const aiVisionModal = document.getElementById('aiVisionModal');
    const aiVisionTile = document.querySelector('[data-method="AI Vision"]');
    
    console.log('AI Vision Modal:', aiVisionModal);
    console.log('AI Vision Tile:', aiVisionTile);
    
    if (!aiVisionModal) {
        console.error('AI Vision Modal not found!');
        return;
    }
    
    if (!aiVisionTile) {
        console.error('AI Vision Tile not found!');
        return;
    }
    
    // Simple AI Vision function
    function openAIVision() {
        console.log('Opening AI Vision...');
        if (aiVisionModal) {
            aiVisionModal.setAttribute('aria-hidden', 'false');
            aiVisionModal.classList.add('show');
            console.log('AI Vision modal opened successfully');
        } else {
            console.error('AI Vision modal not found!');
        }
    }
    
    function closeAIVision() {
        console.log('Closing AI Vision...');
        if (aiVisionModal) {
            aiVisionModal.classList.remove('show');
            setTimeout(() => {
                aiVisionModal.setAttribute('aria-hidden', 'true');
            }, 400);
            console.log('AI Vision modal closed');
        }
    }
    
    // Add click listener to AI Vision tile
    aiVisionTile.addEventListener('click', function() {
        console.log('AI Vision tile clicked');
        openAIVision();
    });
    
    // Add close listener
    const closeBtn = document.getElementById('aiVisionClose');
    if (closeBtn) {
        closeBtn.addEventListener('click', closeAIVision);
        console.log('Close button listener added');
    } else {
        console.error('Close button not found!');
    }
    
    console.log('AI Vision debug initialization complete');
});
