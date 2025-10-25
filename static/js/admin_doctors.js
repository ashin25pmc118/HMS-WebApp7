document.addEventListener('DOMContentLoaded', function() {
    // =========================================================================
    // ELEMENT SELECTORS
    // =========================================================================
    const addDoctorModal = document.getElementById('add-doctor-modal');
    const viewDoctorModal = document.getElementById('view-doctor-modal');
    const modalTitle = document.getElementById('modal-title');
    const modalSubmitBtn = document.getElementById('modal-submit-btn');
    const doctorForm = document.getElementById('doctor-form');
    const photoInput = document.getElementById('doctor-photo-input');
    const photoPreview = document.getElementById('photo-preview');
    const defaultPhotoUrl = photoPreview.src;
    
    // Buttons
    const addDoctorBtn = document.getElementById('add-doctor-btn');
    const addFirstDoctorBtn = document.getElementById('add-first-doctor');
    const modalCloseBtn = document.getElementById('modal-close-btn');
    const modalCancelBtn = document.getElementById('modal-cancel-btn');
    const viewModalCloseBtn = document.getElementById('view-modal-close-btn');
    const viewModalCancelBtn = document.getElementById('view-modal-cancel-btn');
    
    // Search and filter elements
    const searchInput = document.getElementById('search-doctors');
    const specialtyFilter = document.getElementById('specialty-filter');
    const doctorGrid = document.getElementById('doctor-grid');
    const doctorCards = document.querySelectorAll('.doctor-card');
    const doctorCount = document.getElementById('doctor-count');

    // =========================================================================
    // SEARCH AND FILTER FUNCTIONALITY
    // =========================================================================
    function filterDoctors() {
        const searchTerm = searchInput.value.toLowerCase().trim();
        const selectedSpecialty = specialtyFilter.value;
        
        let visibleCount = 0;
        
        doctorCards.forEach(card => {
            const doctorName = card.getAttribute('data-name').toLowerCase();
            const doctorSpecialty = card.getAttribute('data-specialty');
            
            const matchesSearch = searchTerm === '' || 
                doctorName.includes(searchTerm) || 
                doctorSpecialty.toLowerCase().includes(searchTerm);
            
            const matchesSpecialty = selectedSpecialty === '' || 
                doctorSpecialty === selectedSpecialty;
            
            if (matchesSearch && matchesSpecialty) {
                card.classList.remove('hidden');
                visibleCount++;
            } else {
                card.classList.add('hidden');
            }
        });
        
        // Update doctor count
        doctorCount.textContent = visibleCount;
        
        // Show no results message if needed
        const noDoctorsElement = document.querySelector('.no-doctors');
        if (visibleCount === 0 && doctorCards.length > 0) {
            if (!noDoctorsElement) {
                const noResults = document.createElement('div');
                noResults.className = 'no-doctors';
                noResults.innerHTML = `
                    <i class="fas fa-user-md fa-3x"></i>
                    <h3>No Doctors Found</h3>
                    <p>Try adjusting your search or filter criteria.</p>
                `;
                doctorGrid.appendChild(noResults);
            }
        } else if (noDoctorsElement && visibleCount > 0) {
            noDoctorsElement.remove();
        }
    }
    
    // Event listeners for search and filter
    if (searchInput) {
        searchInput.addEventListener('input', filterDoctors);
    }
    if (specialtyFilter) {
        specialtyFilter.addEventListener('change', filterDoctors);
    }

    // =========================================================================
    // MODAL UTILITY FUNCTIONS
    // =========================================================================
    function showModal(modal) {
        if (modal) modal.style.display = 'flex';
        document.body.style.overflow = 'hidden';
    }
    
    function hideModal(modal) {
        if (modal) modal.style.display = 'none';
        document.body.style.overflow = 'auto';
    }

    function resetFormToAddMode() {
        modalTitle.textContent = 'Add New Doctor';
        modalSubmitBtn.textContent = 'Add Doctor';
        doctorForm.reset();
        
        // Reset photo preview
        photoPreview.src = defaultPhotoUrl;
        
        // Clear file input
        if (photoInput) {
            photoInput.value = '';
        }
        
        // Remove any hidden doctor_id field
        const existingDoctorId = doctorForm.querySelector('input[name="doctor_id"]');
        if (existingDoctorId) {
            existingDoctorId.remove();
        }
    }

    function populateForm(doctorData) {
        // Set form fields
        document.getElementById('full_name').value = doctorData.fullName || '';
        document.getElementById('email').value = doctorData.email || '';
        document.getElementById('password').value = doctorData.password || '';
        document.getElementById('contact_number').value = doctorData.phone || '';
        document.getElementById('specialty_id').value = doctorData.specialty_id || '';
        document.getElementById('date_of_birth').value = doctorData.date_of_birth || '';
        document.getElementById('experience').value = doctorData.experience || '';
        document.getElementById('schedule').value = doctorData.schedule || '';
        document.getElementById('qualification').value = doctorData.qualification || '';
        document.getElementById('department').value = doctorData.department || '';
        document.getElementById('biography').value = doctorData.biography || '';
        
        // Set photo preview
        if (doctorData.photoUrl) {
            photoPreview.src = doctorData.photoUrl;
        }
        
        // Change modal to edit mode
        modalTitle.textContent = 'Edit Doctor';
        modalSubmitBtn.textContent = 'Save Changes';
        
        // Add hidden field for doctor_id if not exists
        let doctorIdInput = doctorForm.querySelector('input[name="doctor_id"]');
        if (!doctorIdInput) {
            doctorIdInput = document.createElement('input');
            doctorIdInput.type = 'hidden';
            doctorIdInput.name = 'doctor_id';
            doctorForm.appendChild(doctorIdInput);
        }
        doctorIdInput.value = doctorData.doctor_id;
    }

    function populateViewModal(doctorData) {
        // Populate view modal with doctor data
        document.getElementById('view-doctor-name').textContent = `Dr. ${doctorData.firstName} ${doctorData.lastName}`;
        document.getElementById('view-doctor-specialty').textContent = doctorData.department || 'General Practice';
        document.getElementById('view-doctor-email').textContent = doctorData.email || 'Not provided';
        document.getElementById('view-doctor-phone').textContent = doctorData.phone || 'Not provided';
        
        // Format date of birth
        if (doctorData.date_of_birth) {
            const dob = new Date(doctorData.date_of_birth);
            document.getElementById('view-doctor-dob').textContent = dob.toLocaleDateString('en-US', {
                year: 'numeric',
                month: 'long',
                day: 'numeric'
            });
        } else {
            document.getElementById('view-doctor-dob').textContent = 'Not specified';
        }
        
        document.getElementById('view-doctor-experience').textContent = doctorData.experience || 'Not specified';
        document.getElementById('view-doctor-qualification').textContent = doctorData.qualification || 'Not specified';
        document.getElementById('view-doctor-schedule').textContent = doctorData.schedule || 'Not specified';
        document.getElementById('view-doctor-biography').textContent = doctorData.biography || 'No biography provided.';
        
        // Set photo
        const viewPhoto = document.getElementById('view-doctor-photo');
        if (doctorData.photoUrl) {
            viewPhoto.src = doctorData.photoUrl;
        } else {
            viewPhoto.src = defaultPhotoUrl;
        }
    }

    // =========================================================================
    // MODAL EVENT LISTENERS
    // =========================================================================
    
    // Add Doctor Modal
    if (addDoctorBtn) {
        addDoctorBtn.addEventListener('click', function() {
            resetFormToAddMode();
            showModal(addDoctorModal);
        });
    }
    
    if (addFirstDoctorBtn) {
        addFirstDoctorBtn.addEventListener('click', function() {
            resetFormToAddMode();
            showModal(addDoctorModal);
        });
    }
    
    if (modalCloseBtn) {
        modalCloseBtn.addEventListener('click', function() {
            hideModal(addDoctorModal);
        });
    }
    
    if (modalCancelBtn) {
        modalCancelBtn.addEventListener('click', function() {
            hideModal(addDoctorModal);
        });
    }
    
    // View Doctor Modal
    if (viewModalCloseBtn) {
        viewModalCloseBtn.addEventListener('click', function() {
            hideModal(viewDoctorModal);
        });
    }
    
    if (viewModalCancelBtn) {
        viewModalCancelBtn.addEventListener('click', function() {
            hideModal(viewDoctorModal);
        });
    }
    
    // Close modals when clicking outside
    window.addEventListener('click', function(event) {
        if (event.target === addDoctorModal) {
            hideModal(addDoctorModal);
        }
        if (event.target === viewDoctorModal) {
            hideModal(viewDoctorModal);
        }
    });

    // =========================================================================
    // PHOTO UPLOAD PREVIEW
    // =========================================================================
    if (photoInput && photoPreview) {
        photoInput.addEventListener('change', function() {
            const file = this.files[0];
            if (file) {
                const reader = new FileReader();
                reader.onload = function(e) {
                    photoPreview.src = e.target.result;
                }
                reader.readAsDataURL(file);
            }
        });
    }

    // =========================================================================
    // DOCTOR CARD ACTIONS (EDIT, DELETE, VIEW)
    // =========================================================================
    if (doctorGrid) {
        doctorGrid.addEventListener('click', async (e) => {
            const button = e.target.closest('button');
            if (!button) return;

            const doctorId = button.getAttribute('data-doctor-id');
            if (!doctorId) return;

            // DELETE ACTION
            if (button.classList.contains('btn-delete')) {
                if (confirm('Are you sure you want to delete this doctor? This action cannot be undone.')) {
                    try {
                        const response = await fetch(`/admin/delete_doctor/${doctorId}`, {
                            method: 'POST',
                            headers: {
                                'Content-Type': 'application/json',
                            }
                        });
                        
                        if (response.redirected) {
                            // If the response is a redirect, follow it
                            window.location.href = response.url;
                            return;
                        }
                        
                        const result = await response.json();
                        
                        if (result.success) {
                            flashMessage(result.message, 'success');
                            // Remove the doctor card from DOM
                            const doctorCard = button.closest('.doctor-card');
                            if (doctorCard) {
                                doctorCard.remove();
                                // Update doctor count
                                const remainingDoctors = document.querySelectorAll('.doctor-card:not(.hidden)').length;
                                doctorCount.textContent = remainingDoctors;
                            }
                        } else {
                            flashMessage(result.message, 'error');
                        }
                    } catch (error) {
                        console.error('Error:', error);
                        flashMessage('Error deleting doctor. Please try again.', 'error');
                    }
                }
                return;
            }

            // VIEW ACTION
            if (button.classList.contains('btn-view')) {
                try {
                    // FIXED: Use the correct endpoint from Flask routes
                    const response = await fetch(`/admin/get_doctor_details/${doctorId}`);
                    if (!response.ok) throw new Error('Doctor data could not be fetched.');
                    
                    const data = await response.json();
                    populateViewModal(data);
                    showModal(viewDoctorModal);
                    
                } catch (error) {
                    console.error('Error:', error);
                    flashMessage('Could not retrieve doctor details. Please try again.', 'error');
                }
                return;
            }

            // EDIT ACTION
            if (button.classList.contains('btn-edit')) {
                try {
                    // FIXED: Use the correct endpoint from Flask routes
                    const response = await fetch(`/admin/get_doctor_details/${doctorId}`);
                    if (!response.ok) throw new Error('Doctor data could not be fetched.');

                    const data = await response.json();
                    populateForm(data);
                    showModal(addDoctorModal);

                } catch (error) {
                    console.error('Error:', error);
                    flashMessage('Could not retrieve doctor details. Please try again.', 'error');
                }
            }
        });
    }

    // =========================================================================
    // FORM SUBMISSION HANDLING
    // =========================================================================
    if (doctorForm) {
        doctorForm.addEventListener('submit', async function(e) {
            e.preventDefault();
            
            const formData = new FormData(this);
            const doctorId = formData.get('doctor_id');
            const isEdit = !!doctorId;
            
            // FIXED: Use the correct endpoints from Flask routes
            const url = isEdit ? `/admin/update_doctor/${doctorId}` : '/admin/add_doctor';
            
            try {
                const response = await fetch(url, {
                    method: 'POST',
                    body: formData
                });
                
                if (response.redirected) {
                    // If the response is a redirect, follow it
                    window.location.href = response.url;
                    return;
                }
                
                // Try to parse as JSON, but handle non-JSON responses
                const contentType = response.headers.get('content-type');
                if (contentType && contentType.includes('application/json')) {
                    const result = await response.json();
                    if (result.success) {
                        flashMessage(result.message, 'success');
                        hideModal(addDoctorModal);
                        // Reload the page to reflect changes
                        setTimeout(() => {
                            window.location.reload();
                        }, 1500);
                    } else {
                        flashMessage(result.message, 'error');
                    }
                } else {
                    // If not JSON, assume success and reload
                    flashMessage(isEdit ? 'Doctor updated successfully!' : 'Doctor added successfully!', 'success');
                    hideModal(addDoctorModal);
                    setTimeout(() => {
                        window.location.reload();
                    }, 1500);
                }
            } catch (error) {
                console.error('Error:', error);
                flashMessage('An error occurred. Please try again.', 'error');
            }
        });
    }

    // =========================================================================
    // HELPER FUNCTIONS
    // =========================================================================
    function flashMessage(message, type) {
        // Create flash message element
        const flashDiv = document.createElement('div');
        flashDiv.className = `flash-message ${type}`;
        flashDiv.innerHTML = `
            <i class="fas fa-${type === 'success' ? 'check-circle' : 'exclamation-circle'}"></i>
            ${message}
        `;
        
        // Add to flash messages container
        const flashContainer = document.querySelector('.flash-messages');
        if (flashContainer) {
            flashContainer.appendChild(flashDiv);
        } else {
            // Create container if it doesn't exist
            const container = document.createElement('div');
            container.className = 'flash-messages';
            container.appendChild(flashDiv);
            document.querySelector('.main-content').insertBefore(container, document.querySelector('.main-content').firstChild);
        }
        
        // Remove after 5 seconds
        setTimeout(() => {
            flashDiv.remove();
        }, 5000);
    }
});