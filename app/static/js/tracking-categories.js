document.addEventListener("DOMContentLoaded", () => {
    const form = document.getElementById("pet-form");
    const customInput = document.getElementById("custom-category-input");
    const addCustomButton = document.getElementById("add-custom-category");
    const customList = document.getElementById("custom-category-list");

    let checkboxCounter = 0;

    function findCategoryCheckbox(category) {
        return Array.from(
            document.querySelectorAll(
                'input[name="tracking_categories"]'
            )
        ).find(
            checkbox =>
                checkbox.value.toLowerCase() === category.toLowerCase()
        );
    }

    function addCategoryCheckbox(category) {
        const column = document.createElement("div");
        column.className = "col-md-6 col-lg-4";

        const wrapper = document.createElement("div");
        wrapper.className = "form-check";

        const checkbox = document.createElement("input");
        checkbox.type = "checkbox";
        checkbox.className = "form-check-input";
        checkbox.name = "tracking_categories";
        checkbox.value = category;
        checkbox.id = `custom-category-${++checkboxCounter}`;
        checkbox.checked = true;

        const label = document.createElement("label");
        label.className = "form-check-label";
        label.htmlFor = checkbox.id;
        label.textContent = category;

        wrapper.appendChild(checkbox);
        wrapper.appendChild(label);
        column.appendChild(wrapper);
        customList.appendChild(column);
    }

    addCustomButton.addEventListener("click", () => {
        const category = customInput.value.trim();

        if (!category) {
            return;
        }

        if (findCategoryCheckbox(category)) {
            alert("This category already exists.");
            return;
        }

        addCategoryCheckbox(category);
        customInput.value = "";
    });

    customInput.addEventListener("keydown", event => {
        if (event.key === "Enter") {
            event.preventDefault();
            addCustomButton.click();
        }
    });

    form.addEventListener("submit", event => {
        const selectedCategories = document.querySelectorAll(
            'input[name="tracking_categories"]:checked'
        );

        if (selectedCategories.length === 0) {
            event.preventDefault();
            alert("Please select at least one tracking category.");
        }
    });
});
