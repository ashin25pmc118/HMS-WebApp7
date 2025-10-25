document.addEventListener('DOMContentLoaded', () => {

    // =========================================================================
    // HERO SLIDER LOGIC (HORIZONTAL SLIDE - MODIFIED)
    // =========================================================================
    const heroWrapper = document.querySelector('.hero-section .slider-wrapper');
    // Select slides excluding potential clones initially if your HTML uses them
    const heroSlides = document.querySelectorAll('.hero-section .slide:not(.clone)');
    const heroPrevBtn = document.querySelector('.hero-section .slider-arrow.left');
    const heroNextBtn = document.querySelector('.hero-section .slider-arrow.right');
    // Check if a clone exists (assuming one clone of the first slide is at the end)
    const firstClone = document.querySelector('.hero-section .slide.first-clone');

    // Only proceed if essential elements and more than one slide exist
    if (heroWrapper && heroSlides.length > 0 && heroPrevBtn && heroNextBtn) {
        let currentHeroSlide = 0;
        const totalRealSlides = heroSlides.length; // Number of actual slides
        let autoHeroSlideInterval;
        let isTransitioning = false; // Flag to prevent rapid clicks

        // --- Function to move to a specific slide ---
        const goToHeroSlide = (slideIndex, useTransition = true) => {
            if (isTransitioning && useTransition) return; // Prevent interrupting active transition
            isTransitioning = true;

            // Apply or remove transition based on parameter
            heroWrapper.style.transition = useTransition ? 'transform 0.7s ease-in-out' : 'none';

            // Calculate the translation based on the slide index
            const offset = slideIndex * -100;
            heroWrapper.style.transform = `translateX(${offset}%)`;
            currentHeroSlide = slideIndex;

            // Use setTimeout to reset the transition flag *after* the CSS transition duration
            const transitionDuration = useTransition ? 700 : 0; // Match CSS duration
            setTimeout(() => {
                isTransitioning = false;

                // --- Seamless Looping Logic (Requires '.first-clone' in HTML) ---
                if (firstClone && currentHeroSlide === totalRealSlides) {
                    // If we landed on the clone (which looks like the first slide)
                    // jump back to the *actual* first slide without animation
                    goToHeroSlide(0, false);
                }
                // Note: Seamless backward looping would require a clone of the last slide *before* the first slide in HTML.
                // This implementation primarily handles seamless forward looping.

            }, transitionDuration + 50); // Add a small buffer (50ms)
        };

        // --- Functions for next and previous slide ---
        const nextHeroSlide = () => {
             if (isTransitioning) return; // Prevent multiple calls while sliding
             // Move to the next index. If it goes beyond the last real slide,
             // goToHeroSlide will handle the jump using the clone (if it exists).
             goToHeroSlide(currentHeroSlide + 1);
        };

        const prevHeroSlide = () => {
             if (isTransitioning) return; // Prevent multiple calls while sliding

             if (currentHeroSlide > 0) {
                 // If not on the first slide, simply go back one.
                 goToHeroSlide(currentHeroSlide - 1);
             } else {
                 // If on the first slide, loop back to the last *real* slide.
                 // This won't be seamless without a clone at the beginning.
                 goToHeroSlide(totalRealSlides - 1);
             }
        };

        // --- Functions to control automatic sliding ---
        const startAutoHeroSlide = () => {
            clearInterval(autoHeroSlideInterval); // Clear existing interval first
            autoHeroSlideInterval = setInterval(nextHeroSlide, 5000);
        };

        const stopAutoHeroSlide = () => {
            clearInterval(autoHeroSlideInterval);
        };

        // --- Event Listeners ---
        heroNextBtn.addEventListener('click', () => {
            nextHeroSlide();
            stopAutoHeroSlide(); // Stop auto slide on manual click
            // Optionally restart timer: startAutoHeroSlide();
        });

        heroPrevBtn.addEventListener('click', () => {
            prevHeroSlide();
            stopAutoHeroSlide(); // Stop auto slide on manual click
            // Optionally restart timer: startAutoHeroSlide();
        });

        // Pause auto-slide on hover (Optional but recommended)
        heroWrapper.addEventListener('mouseenter', stopAutoHeroSlide);
        heroWrapper.addEventListener('mouseleave', startAutoHeroSlide);

        // --- Initialize ---
        goToHeroSlide(0, false); // Start at the first slide without transition
        startAutoHeroSlide(); // Start automatic transitions

    } else {
        // Hide arrows if there's only one slide or elements are missing
        console.warn("Hero slider elements not found or only one slide present. Hiding controls.");
        if(heroPrevBtn) heroPrevBtn.style.display = 'none';
        if(heroNextBtn) heroNextBtn.style.display = 'none';
    }


    // =========================================================================
    // DOCTOR SLIDER LOGIC (Keep original logic - it's already a slider)
    // =========================================================================
    const doctorSliderWrapper = document.querySelector('.doctor-slider-wrapper');
    const doctorSlider = document.querySelector('.doctor-slider');
    const doctorPrevBtn = document.querySelector('.slider-btn.prev');
    const doctorNextBtn = document.querySelector('.slider-btn.next');
    const doctorCards = document.querySelectorAll('.doctor-slider .doctor-card');

    if (doctorSlider && doctorCards.length > 0 && doctorPrevBtn && doctorNextBtn) { // Added checks for buttons
        let currentDoctorIndex = 0;
        let doctorIntervalId;
        let cardsPerView = 3; // Default for desktop

        const updateCardsPerView = () => {
            if (window.innerWidth < 768) {
                cardsPerView = 1;
            } else if (window.innerWidth < 1024) {
                cardsPerView = 2;
            } else {
                cardsPerView = 3;
            }
        };

        const updateSliderPosition = () => {
            updateCardsPerView(); // Ensure cardsPerView is up-to-date
            // Check if doctorCards has elements before accessing offsetWidth
            if (doctorCards.length === 0) return;

            const cardWidth = doctorCards[0].offsetWidth;
            // Provide a default gap if computed style is not available or 0
            const gap = parseInt(window.getComputedStyle(doctorSlider).gap) || 24;
            const moveDistance = (cardWidth + gap) * currentDoctorIndex;

            // Boundary check: Ensure moveDistance doesn't exceed slider width minus viewport width
            const maxTranslate = Math.max(0, doctorSlider.scrollWidth - doctorSliderWrapper.clientWidth);
            const finalMoveDistance = Math.min(moveDistance, maxTranslate);

            doctorSlider.style.transform = `translateX(-${finalMoveDistance}px)`;
        };


        const moveToNextDoctor = () => {
            updateCardsPerView();
            const maxIndex = Math.max(0, doctorCards.length - cardsPerView);

            if (currentDoctorIndex < maxIndex) {
                currentDoctorIndex++;
            } else {
                currentDoctorIndex = 0; // Loop back to start
            }
            updateSliderPosition();
        };

        const moveToPrevDoctor = () => {
            updateCardsPerView();
            const maxIndex = Math.max(0, doctorCards.length - cardsPerView);

            if (currentDoctorIndex > 0) {
                currentDoctorIndex--;
            } else {
                currentDoctorIndex = maxIndex; // Loop to end
            }
            updateSliderPosition();
        };

        const startAutoDoctorSlide = () => {
            clearInterval(doctorIntervalId); // Clear existing interval
            doctorIntervalId = setInterval(moveToNextDoctor, 4000);
        };

        const stopAutoDoctorSlide = () => {
            clearInterval(doctorIntervalId);
        };

        // Event listeners for buttons
        doctorNextBtn.addEventListener('click', () => {
            moveToNextDoctor();
            stopAutoDoctorSlide(); // Stop auto on manual click
            // startAutoDoctorSlide(); // Optionally restart timer
        });

        doctorPrevBtn.addEventListener('click', () => {
            moveToPrevDoctor();
            stopAutoDoctorSlide(); // Stop auto on manual click
            // startAutoDoctorSlide(); // Optionally restart timer
        });

        // Pause auto-slide on hover
        if (doctorSliderWrapper) {
            doctorSliderWrapper.addEventListener('mouseenter', stopAutoDoctorSlide);
            doctorSliderWrapper.addEventListener('mouseleave', startAutoDoctorSlide);
        }

        // Initialize
        updateCardsPerView();
        updateSliderPosition(); // Call once initially
        startAutoDoctorSlide(); // Start auto-sliding

        // Recalculate on window resize
        window.addEventListener('resize', updateSliderPosition);

    } else {
         console.warn("Doctor slider elements not found or no cards present.");
         // Optionally hide buttons if slider isn't functional
         if(doctorPrevBtn) doctorPrevBtn.style.display = 'none';
         if(doctorNextBtn) doctorNextBtn.style.display = 'none';
    }


    // =========================================================================
    // SMOOTH SCROLLING FOR ANCHOR LINKS (Keep original)
    // =========================================================================
    document.querySelectorAll('a[href^="#"]').forEach(anchor => {
        anchor.addEventListener('click', function (e) {
            e.preventDefault();
            const targetId = this.getAttribute('href');
             // Check if targetId is just '#' - avoid scrolling in this case
             if (targetId === '#') return;
            const target = document.querySelector(targetId);
            if (target) {
                target.scrollIntoView({
                    behavior: 'smooth',
                    block: 'start'
                });
            }
        });
    });

    // =========================================================================
    // HEADER SCROLL EFFECT (Keep original)
    // =========================================================================
    const header = document.querySelector('.site-header');
    if (header) {
        window.addEventListener('scroll', () => {
            if (window.scrollY > 100) {
                // Use class for better style management if preferred
                header.style.backgroundColor = 'rgba(255, 255, 255, 0.95)';
                header.style.backdropFilter = 'blur(10px)';
            } else {
                header.style.backgroundColor = 'rgb(255, 255, 255)'; // Match initial state from CSS
                header.style.backdropFilter = 'blur(10px)'; // Match initial state
            }
        });
    }

    // =========================================================================
    // ACTIVE NAV LINK HIGHLIGHTING (Keep original)
    // =========================================================================
    const sections = document.querySelectorAll('section[id]');
    const navLinks = document.querySelectorAll('.main-nav a');

    if (sections.length > 0 && navLinks.length > 0) {
        const observerOptions = {
            root: null, // relative to viewport
            rootMargin: '-20% 0px -60% 0px', // Adjust margins to change when link becomes active
            threshold: 0 // Trigger as soon as section enters the margin
        };

        const observer = new IntersectionObserver((entries) => {
            let foundActive = false; // Flag to ensure only one link is active
            entries.forEach(entry => {
                const correspondingLink = document.querySelector(`.main-nav a[href="#${entry.target.id}"]`);
                if (entry.isIntersecting && !foundActive) {
                     // Remove active class from all links first
                    navLinks.forEach(link => link.classList.remove('active'));
                    // Add active class to the corresponding link
                    if (correspondingLink) {
                        correspondingLink.classList.add('active');
                        foundActive = true; // Mark that we found the active section
                    }
                }
                 // Optional: remove active class if element is NOT intersecting
                 // else if (correspondingLink) {
                 //    correspondingLink.classList.remove('active');
                 // }
            });

             // Fallback: If no section is intersecting within the defined margins (e.g., scrolled past all), keep 'Home' active
             if (!foundActive) {
                 navLinks.forEach(link => link.classList.remove('active'));
                 const homeLink = document.querySelector('.main-nav a[href="#"]'); // Assuming home link href is just '#' or '/'
                 if (homeLink) homeLink.classList.add('active');
             }

        }, observerOptions);

        sections.forEach(section => {
            observer.observe(section);
        });
    }


    // =========================================================================
    // ANIMATION ON SCROLL (Keep original)
    // =========================================================================
    const animateOnScroll = () => {
        // More specific selector if needed, e.g., '.about-us-content', '.service-card', etc.
        const elements = document.querySelectorAll('.card, .service-card, .doctor-card, .about-us-content, .about-us-images img');

        if ('IntersectionObserver' in window) {
            const observer = new IntersectionObserver((entries, observerInstance) => {
                entries.forEach(entry => {
                    if (entry.isIntersecting) {
                        entry.target.style.opacity = '1';
                        entry.target.style.transform = 'translateY(0)';
                        observerInstance.unobserve(entry.target); // Stop observing once animated
                    }
                });
            }, {
                threshold: 0.1 // Trigger when 10% of the element is visible
            });

            elements.forEach(element => {
                // Set initial state for animation
                element.style.opacity = '0';
                element.style.transform = 'translateY(30px)';
                element.style.transition = 'opacity 0.6s ease-out, transform 0.6s ease-out';
                observer.observe(element);
            });
        } else {
             // Fallback for older browsers (optional - simply don't animate)
             elements.forEach(element => {
                 element.style.opacity = '1';
                 element.style.transform = 'translateY(0)';
             });
        }
    };

    // Initialize animations
    animateOnScroll(); // Call the function

    // =========================================================================
    // NEWSLETTER FORM SUBMISSION (Keep original)
    // =========================================================================
    const newsletterForm = document.querySelector('.newsletter-form');
    if (newsletterForm) {
        newsletterForm.addEventListener('submit', (e) => {
            e.preventDefault();
            const emailInput = newsletterForm.querySelector('input[type="email"]');
            if (!emailInput) return; // Add check if input exists

            const email = emailInput.value.trim();

            if (email && isValidEmail(email)) {
                // Simulate form submission
                console.log('Subscribing:', email); // Log for debugging
                emailInput.value = '';
                showNotification('Thank you for subscribing to our newsletter!', 'success');
            } else {
                showNotification('Please enter a valid email address.', 'error');
            }
        });
    }

    // =========================================================================
    // HELPER FUNCTIONS (Keep original)
    // =========================================================================
    function isValidEmail(email) {
        // Basic email regex
        const emailRegex = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
        return emailRegex.test(email);
    }

    function showNotification(message, type) {
        // Create notification element
        const notification = document.createElement('div');
        notification.className = `notification ${type}`; // Use classes for styling
        notification.textContent = message;

        document.body.appendChild(notification);

        // Animate in (requires CSS transition)
        // Force reflow before adding class to trigger transition
        void notification.offsetWidth;
        notification.style.transform = 'translateX(0)';


        // Remove after 3 seconds
        setTimeout(() => {
            notification.style.transform = 'translateX(120%)'; // Animate out
            // Remove element after transition finishes
            notification.addEventListener('transitionend', () => {
                if (notification.parentNode) {
                    notification.parentNode.removeChild(notification);
                }
            }, { once: true }); // Ensure listener is removed after firing once
        }, 3000);
    }


    // =========================================================================
    // LAZY LOADING FOR IMAGES (Keep original)
    // =========================================================================
    if ('IntersectionObserver' in window) {
        const imageObserver = new IntersectionObserver((entries, observer) => {
            entries.forEach(entry => {
                if (entry.isIntersecting) {
                    const img = entry.target;
                    const dataSrc = img.getAttribute('data-src'); // Use getAttribute
                    if(dataSrc) {
                        img.src = dataSrc;
                        img.removeAttribute('data-src'); // Remove attribute after loading
                         // Optional: Add a class to indicate loading is complete
                         img.classList.add('lazy-loaded');
                    }
                    imageObserver.unobserve(img); // Unobserve after loading or if no data-src
                }
            });
        }, { rootMargin: '0px 0px 100px 0px' }); // Load images 100px before they enter viewport

        // Select images with data-src attribute
        document.querySelectorAll('img[data-src]').forEach(img => {
            imageObserver.observe(img);
        });
    } else {
        // Fallback for older browsers: Load all images immediately
        document.querySelectorAll('img[data-src]').forEach(img => {
            const dataSrc = img.getAttribute('data-src');
            if(dataSrc) {
                img.src = dataSrc;
                img.removeAttribute('data-src');
                img.classList.add('lazy-loaded');
            }
        });
    }

}); // End DOMContentLoaded