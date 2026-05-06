from flask_sqlalchemy import SQLAlchemy

# one database object is shared by the app and init_db.py.
db = SQLAlchemy()


class Product(db.Model):
    """a shop item shown on the product cards and detail pages."""
    id = db.Column(db.Integer, primary_key=True)

    # these fields are the product details required by the coursework brief.
    name = db.Column(db.String(100), nullable=False)
    description = db.Column(db.Text, nullable=False)
    price = db.Column(db.Float, nullable=False)

    # only the image filename is stored; the actual files live in static/images.
    image = db.Column(db.String(120), nullable=False)
    environmental_impact = db.Column(db.Float, nullable=False)

    # deleting a product should also remove its reviews, so the database stays tidy.
    reviews = db.relationship("Review", backref="product", cascade="all, delete-orphan")


class Review(db.Model):
    """a short visitor review linked to one product."""
    id = db.Column(db.Integer, primary_key=True)

    # product_id connects the review back to the item it belongs to.
    product_id = db.Column(db.Integer, db.ForeignKey("product.id"), nullable=False)
    customer_name = db.Column(db.String(80), nullable=False)
    rating = db.Column(db.Integer, nullable=False)
    comment = db.Column(db.Text, nullable=False)
