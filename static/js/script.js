const popup = document.getElementById("ajaxPopup");

// keep the hover card near the mouse without hiding the product card.
function movePopup(event) {
    if (!popup) return;
    popup.style.left = `${event.clientX + 18}px`;
    popup.style.top = `${event.clientY + 18}px`;
}

function setPopupContent(data) {
    // build the popup with textContent so product text is shown safely.
    const title = document.createElement("strong");
    title.textContent = data.name;

    const description = document.createElement("span");
    description.textContent = data.description;

    const meta = document.createElement("span");
    meta.textContent = `${data.price} · ${data.environmental_impact}`;

    popup.replaceChildren(title, document.createElement("br"), description, document.createElement("br"), document.createElement("br"), meta);
}

function showProductDetails(card, event) {
    const productId = card.dataset.productId;

    // this is the ajax part: ask flask for the product details without changing page.
    fetch(`/product/${productId}/json`)
        .then(response => {
            if (!response.ok) {
                throw new Error("Product details request failed");
            }
            return response.json();
        })
        .then(data => {
            setPopupContent(data);
            popup.hidden = false;
            movePopup(event);
        })
        .catch(() => {
            popup.textContent = "Product details could not be loaded.";
            popup.hidden = false;
            movePopup(event);
        });
}

function hideProductDetails() {
    if (popup) popup.hidden = true;
}

// product cards are added by jinja, then javascript adds the hover behaviour.
document.querySelectorAll(".product-card").forEach(card => {
    card.addEventListener("mouseenter", event => showProductDetails(card, event));
    card.addEventListener("mousemove", movePopup);
    card.addEventListener("mouseleave", hideProductDetails);
});
