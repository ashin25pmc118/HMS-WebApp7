from flask import Blueprint, render_template, current_app
from app.models import Doctor
from app.routes.admin import get_current_hero_images, get_hero_images, get_default_hero_url

bp = Blueprint('main', __name__)

@bp.route("/")
def index():
    try:
        all_doctors = Doctor.query.all()
        from app.models import HeroImage
        from app.routes.admin import get_current_hero_images, get_hero_images
        hero_images = get_hero_images()
        current_hero_urls = get_current_hero_images()
        return render_template("homepage.html", 
                             doctors=all_doctors, 
                             hero_image_urls=current_hero_urls,
                             hero_images=hero_images)
    except Exception as e:
        current_app.logger.error(f"Error loading homepage: {e}")
        return render_template("homepage.html", 
                             doctors=[], 
                             hero_image_urls=[get_default_hero_url()], 
                             hero_images=[])