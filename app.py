import os
import re
from flask import Flask, render_template, request, redirect, url_for, session, jsonify, flash
from sqlalchemy import or_
from models import db, Product, Review

app = Flask(__name__)
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///database.db"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
# flask uses this to sign session cookies, including each visitor's basket.
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "campus-essentials-coursework-secret-v1")

db.init_app(app)


def get_basket():
    """get this visitor's basket from their own session."""
    return session.setdefault("basket", [])


def basket_products():
    """turn the product ids in the basket into product rows for the basket page."""
    basket = get_basket()
    product_ids = set(basket)
    products = Product.query.filter(Product.id.in_(product_ids)).all() if product_ids else []
    products_by_id = {product.id: product for product in products}

    basket_rows = []
    # dict.fromkeys keeps the basket order but removes duplicate ids for display.
    for product_id in dict.fromkeys(basket):
        product = products_by_id.get(product_id)
        if product is None:
            continue
        quantity = basket.count(product.id)
        basket_rows.append({
            "product": product,
            "quantity": quantity,
            "line_total": product.price * quantity
        })
    return basket_rows


def build_order_snapshot(rows, total, customer_name, address):
    """save the last order so the invoice can still show after checkout clears the basket."""
    return {
        "customer_name": customer_name,
        "address": address,
        "total": total,
        "lines": [
            {
                "name": row["product"].name,
                "quantity": row["quantity"],
                "item_price": row["product"].price,
                "line_total": row["line_total"],
                "environmental_impact": row["product"].environmental_impact,
            }
            for row in rows
        ],
    }


def clean_text(field_name):
    """strip form text in one place so route code is easier to read."""
    return request.form.get(field_name, "").strip()


# this route builds the main shop page, including search and the required sorting.
@app.route("/")
def index():
    sort = request.args.get("sort", "name")
    search = request.args.get("q", "").strip()

    query = Product.query
    if search:
        # search is an extra feature, so it checks both names and descriptions.
        search_pattern = f"%{search}%"
        query = query.filter(
            or_(
                Product.name.ilike(search_pattern),
                Product.description.ilike(search_pattern),
            )
        )

    # sorting is required by the brief: name, price, or carbon impact.
    if sort == "price":
        query = query.order_by(Product.price.asc())
    elif sort == "impact":
        query = query.order_by(Product.environmental_impact.asc())
    else:
        query = query.order_by(Product.name.asc())

    products = query.all()
    return render_template(
        "index.html",
        products=products,
        sort=sort,
        search=search,
    )


# this is the full product page after someone clicks a card or image.
@app.route("/product/<int:product_id>")
def product_detail(product_id):
    product = Product.query.get_or_404(product_id)
    return render_template("product.html", product=product)


# javascript calls this route for the hover popup on the shop page.
@app.route("/product/<int:product_id>/json")
def product_json(product_id):
    product = Product.query.get_or_404(product_id)
    return jsonify({
        "name": product.name,
        "description": product.description,
        "price": f"£{product.price:.2f}",
        "environmental_impact": f"{product.environmental_impact:.1f} kg CO₂e"
    })


# adding to basket only needs a product id because the basket is saved in the session.
@app.route("/basket/add/<int:product_id>", methods=["POST"])
def add_to_basket(product_id):
    Product.query.get_or_404(product_id)
    basket = get_basket()
    basket.append(product_id)
    session.modified = True
    flash("Item added to your basket.", "success")
    return redirect(request.referrer or url_for("index"))


# this page shows the visitor's own basket and total price.
@app.route("/basket")
def basket():
    basket_rows = basket_products()
    total = sum(row["line_total"] for row in basket_rows)
    return render_template("basket.html", rows=basket_rows, total=total)


# remove one copy of the selected product, so quantities can go down by one.
@app.route("/basket/remove/<int:product_id>", methods=["POST"])
def remove_from_basket(product_id):
    basket = get_basket()
    if product_id in basket:
        basket.remove(product_id)
        session.modified = True
        flash("One item was removed from the basket.", "info")
    return redirect(url_for("basket"))


# clearing is useful if the visitor wants to restart their order.
@app.route("/basket/clear", methods=["POST"])
def clear_basket():
    session["basket"] = []
    session.modified = True
    flash("Basket cleared.", "info")
    return redirect(url_for("basket"))


# checkout validates the form but does not take a real payment.
@app.route("/checkout", methods=["GET", "POST"])
def checkout():
    basket_rows = basket_products()
    total = sum(row["line_total"] for row in basket_rows)
    errors = []

    if request.method == "POST":
        name = clean_text("name")
        address = clean_text("address")
        card_number = clean_text("card_number")
        expiry = clean_text("expiry")
        cvv = clean_text("cvv")

        # the coursework asks for 16 digits, but spaces and dashes are allowed.
        digits_only = re.sub(r"[\s-]", "", card_number)

        if not basket_rows:
            errors.append("Your basket is empty.")
        if not name:
            errors.append("Name is required.")
        if not address:
            errors.append("Delivery address is required.")
        if not re.fullmatch(r"\d{16}", digits_only):
            errors.append("Card number must contain exactly 16 digits. Spaces and dashes are allowed.")
        if not re.fullmatch(r"(0[1-9]|1[0-2])/\d{2}", expiry):
            errors.append("Expiry date must be in MM/YY format.")
        if not re.fullmatch(r"\d{3}", cvv):
            errors.append("CVV must be exactly 3 digits.")

        if not errors:
            session["last_order"] = build_order_snapshot(basket_rows, total, name, address)
            session["basket"] = []
            session.modified = True
            return render_template("success.html", total=total, name=name)

    return render_template("checkout.html", rows=basket_rows, total=total, errors=errors)


# reviews are an extra feature linked to a single product.
@app.route("/review/<int:product_id>", methods=["POST"])
def add_review(product_id):
    product = Product.query.get_or_404(product_id)
    customer_name = clean_text("customer_name")
    comment = clean_text("comment")
    rating_text = clean_text("rating")

    if not customer_name or not comment or not rating_text.isdigit():
        flash("Please complete all review fields correctly.", "danger")
        return redirect(url_for("product_detail", product_id=product.id))

    rating = int(rating_text)
    if rating < 1 or rating > 5:
        flash("Rating must be between 1 and 5.", "danger")
        return redirect(url_for("product_detail", product_id=product.id))

    review = Review(product_id=product.id, customer_name=customer_name, rating=rating, comment=comment)
    db.session.add(review)
    db.session.commit()
    flash("Review submitted.", "success")
    return redirect(url_for("product_detail", product_id=product.id))


# the invoice is another extra feature, using the last saved checkout details.
@app.route("/invoice")
def invoice():
    order = session.get("last_order")
    if not order:
        flash("Complete checkout before viewing an invoice.", "info")
        return redirect(url_for("basket"))
    return render_template("invoice.html", order=order)


# this lets me clear old test invoices without deleting the whole database.
@app.route("/invoice/delete", methods=["GET", "POST"])
def delete_invoice():
    session.pop("last_order", None)
    session.modified = True
    flash("Past invoice deleted.", "info")
    return redirect(url_for("index"))


if __name__ == "__main__":
    # port 5001 avoids clashes with services that often use 5000 on macos.
    # debug is off because this environment is missing flask.debughelpers.
    app.run(debug=False, port=5001)
