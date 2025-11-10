// Module navigation
document.addEventListener('DOMContentLoaded', function() {
    const moduleItems = document.querySelectorAll('.module-item');
    const moduleContents = document.querySelectorAll('.module-content');

    moduleItems.forEach(item => {
        item.addEventListener('click', function() {
            const targetModule = this.getAttribute('data-module');

            // Remove active class from all items and contents
            moduleItems.forEach(mi => mi.classList.remove('active'));
            moduleContents.forEach(mc => mc.classList.remove('active'));

            // Add active class to clicked item
            this.classList.add('active');

            // Show corresponding content
            const targetContent = document.getElementById(targetModule);
            if (targetContent) {
                targetContent.classList.add('active');
                // Scroll to top of content
                window.scrollTo({ top: 0, behavior: 'smooth' });
            }
        });
    });
});
