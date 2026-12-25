const csrfToken = () => document.querySelector("[name=csrfmiddlewaretoken]").value;
const money = (value) => `$${Number(value).toFixed(2)}`;

// Forms that delete something ask first.
document.querySelectorAll("[data-confirm]").forEach((form) => {
    form.addEventListener("submit", (event) => {
        if (!window.confirm(form.dataset.confirm)) event.preventDefault();
    });
});

// Lists and the price slider apply the filter as soon as they change.
document.querySelectorAll("[data-auto-submit]").forEach((form) => {
    form.addEventListener("change", (event) => {
        if (event.target.matches("select, [type=range]")) form.requestSubmit();
    });
});

const priceRange = document.getElementById("max_price");
if (priceRange) {
    priceRange.addEventListener("input", () => {
        document.getElementById("price-value").textContent = priceRange.value;
    });
}

// Cart: save a new quantity, then show the totals calculated by the server.
document.querySelectorAll("input.quantity").forEach((input) => {
    let saved = input.value;
    input.addEventListener("change", async () => {
        const row = input.closest("[data-item]");
        const message = document.getElementById("cart-error");
        let data;
        try {
            const response = await fetch(input.dataset.url, {
                method: "POST",
                headers: { "Content-Type": "application/json", "X-CSRFToken": csrfToken() },
                body: JSON.stringify({ item_id: row.dataset.item, quantity: input.value }),
            });
            data = await response.json();
        } catch {
            data = { success: false, error: "The cart was not saved. Try again." };
        }
        message.hidden = data.success;
        if (!data.success) {
            message.textContent = data.error;
            input.value = saved;
            return;
        }
        saved = input.value;
        row.querySelector(".item-total").textContent = money(data.item_total);
        document.getElementById("subtotal").textContent = money(data.subtotal);
        document.getElementById("total").textContent = money(data.total);
        document.getElementById("cart-count").textContent = data.count;
    });
});

// Product form: add a category without leaving the page.
const addCategory = document.getElementById("add-category");
if (addCategory) {
    addCategory.addEventListener("click", async () => {
        const name = window.prompt("Name of the new category");
        if (!name) return;
        const response = await fetch(addCategory.dataset.url, {
            method: "POST",
            headers: { "X-CSRFToken": csrfToken() },
            body: new URLSearchParams({ name }),
        });
        const data = await response.json();
        if (!response.ok) {
            window.alert(data.error);
            return;
        }
        const select = document.getElementById("id_category");
        const existing = [...select.options].find((option) => option.value === String(data.id));
        if (existing) existing.selected = true;
        else select.add(new Option(data.name, data.id, true, true));
    });
}
