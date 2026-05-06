from app import app
from models import db, Product, Review

# these sample products give enough data to test the whole shop.
products = [
    Product(
        name="StudyReady Laptop",
        description="A reliable refurbished laptop for essays, research, lecture notes, streaming and video calls. It has a fast solid-state drive and a battery checked before dispatch.",
        price=429.99,
        image="laptop.jpg",
        environmental_impact=82.5,
    ),
    Product(
        name="All-Day Power Bank",
        description="A compact USB-C power bank for long library days, commuting and nights out. It can top up a phone, earbuds or tablet without needing a wall socket.",
        price=29.99,
        image="charger.jpg",
        environmental_impact=7.1,
    ),
    Product(
        name="Quiet Study Headphones",
        description="Comfortable wireless headphones with padded ear cups, clear microphones and long battery life for studying, online lectures and shared accommodation.",
        price=64.99,
        image="headphones.jpg",
        environmental_impact=13.8,
    ),
    Product(
        name="Late-Night Desk Lamp",
        description="An adjustable LED desk lamp with warm and cool light settings for reading, revision and late-night assignments. The small base fits neatly on a student desk.",
        price=24.50,
        image="lamp.jpg",
        environmental_impact=8.9,
    ),
    Product(
        name="Campus Day Backpack",
        description="A water-resistant backpack with a padded laptop sleeve, book compartment, bottle pocket, hidden zip pocket and comfortable straps for daily campus use.",
        price=39.00,
        image="backpack.jpg",
        environmental_impact=10.8,
    ),
]

with app.app_context():
    # recreate the sqlite database so testing always starts with the same products.
    db.drop_all()
    db.create_all()
    db.session.add_all(products)
    db.session.commit()

    # one review makes the review section visible as soon as the database is created.
    first_product = Product.query.first()
    sample_review = Review(
        product_id=first_product.id,
        customer_name="Aisha",
        rating=5,
        comment="Fast, clean and perfect for university work. It handled my lecture notes and video calls without any trouble."
    )
    db.session.add(sample_review)
    db.session.commit()

print("Database created with student essentials and one review.")
