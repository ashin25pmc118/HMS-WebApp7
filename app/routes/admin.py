from flask import Blueprint, render_template, request, redirect, url_for, flash, current_app
from app.models import HeroImage
from app.utils import allowed_file, save_image, handle_db_error
from app import db

bp = Blueprint('admin', __name__)

# Helper functions exported for other blueprints (used by main)
def get_hero_images():
    try:
        return HeroImage.query.order_by(HeroImage.display_order.asc(), HeroImage.uploaded_at.desc()).all()
    except Exception as e:
        current_app.logger.error(f"Error fetching hero images: {e}")
        return []


def get_active_hero_images():
    try:
        return HeroImage.query.filter_by(is_active=True).order_by(HeroImage.display_order.asc()).all()
    except Exception as e:
        current_app.logger.error(f"Error fetching active hero images: {e}")
        return []


def get_default_hero_url():
    from flask import url_for
    return url_for('static', filename='img/default-hero.jpg')


def get_current_hero_images():
    active = get_active_hero_images()
    if active:
        return [img.url for img in active]
    return [get_default_hero_url()]


@bp.route('/admin_dashboard')
def dashboard():
    # Minimal admin dashboard route so imports work; template may exist in project
    try:
        hero_images = get_hero_images()
        return render_template('admin_dashboard.html', hero_images=hero_images)
    except Exception as e:
        current_app.logger.error(f"Error loading admin dashboard: {e}")
        return handle_db_error(e)


@bp.route('/admin/upload_hero_image', methods=['POST'])
def upload_hero_image():
    try:
        if 'hero_image_file' not in request.files:
            flash('No file part selected.', 'error')
            return redirect(url_for('admin.dashboard'))

        file = request.files['hero_image_file']
        if file.filename == '':
            flash('No image selected for upload.', 'error')
            return redirect(url_for('admin.dashboard'))

        if file and allowed_file(file.filename):
            filename = save_image(file, 'HERO_UPLOAD_FOLDER')
            if not filename:
                return redirect(url_for('admin.dashboard'))

            new_hero = HeroImage(filename=filename, alt_text=request.form.get('alt_text','').strip() or None, display_order=request.form.get('display_order', 0, type=int), is_active=True)
            db.session.add(new_hero)
            db.session.commit()
            flash('Hero image uploaded successfully!', 'success')
        else:
            flash('Invalid file type. Allowed types are png, jpg, jpeg, gif.', 'error')
    except Exception as e:
        db.session.rollback()
        current_app.logger.error(f"Error uploading hero image: {e}")
        flash(f'Error uploading hero image: {e}', 'error')

    return redirect(url_for('admin.dashboard'))
