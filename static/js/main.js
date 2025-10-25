// Wait for the document to fully load before running the script
document.addEventListener('DOMContentLoaded', () => {

    // --- Select DOM elements ---
    const wrapper = document.querySelector('.slider-wrapper');
    const slides = document.querySelectorAll('.slide');
    const prevButton = document.querySelector('.slider-arrow.left');
    const nextButton = document.querySelector('.slider-arrow.right');

    // --- State variables ---
    let currentSlide = 0;
    const totalSlides = slides.length;
    let autoSlideInterval;

    // --- Function to move to a specific slide ---
    function goToSlide(slideIndex) {
        // Moves the wrapper horizontally based on the slide index
        wrapper.style.transform = `translateX(-${slideIndex * 100}%)`;
        currentSlide = slideIndex;
    }

    // --- Functions for next and previous slide ---
    function nextSlide() {
        // Use modulo operator to loop back to the first slide
        currentSlide = (currentSlide + 1) % totalSlides;
        goToSlide(currentSlide);
    }

    function prevSlide() {
        // Loop back to the last slide if on the first
        currentSlide = (currentSlide - 1 + totalSlides) % totalSlides;
        goToSlide(currentSlide);
    }

    // --- Function to start and reset the automatic slide show ---
    function startAutoSlide() {
        // Call nextSlide every 5 seconds
        autoSlideInterval = setInterval(nextSlide, 5000);
    }

    function resetAutoSlide() {
        clearInterval(autoSlideInterval);
        startAutoSlide();
    }

    // --- Event Listeners ---
    nextButton.addEventListener('click', () => {
        nextSlide();
        resetAutoSlide(); // Reset timer on manual click
    });

    prevButton.addEventListener('click', () => {
        prevSlide();
        resetAutoSlide(); // Reset timer on manual click
    });

    // --- Initialize ---
    goToSlide(0); // Start at the first slide
    startAutoSlide(); // Start the automatic transitions
});