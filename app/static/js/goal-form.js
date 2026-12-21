document.addEventListener("DOMContentLoaded", function () {
    const petSelect = document.getElementById("pet_id");
    const recordTypeSelect = document.getElementById("record_type");
    const categorySelect = document.getElementById("category");
    const subcategorySelect = document.getElementById("subcategory");

    const petCategories = JSON.parse(
        document.getElementById("pet-categories-data").textContent
    );

    const subcategoryOptions = JSON.parse(
        document.getElementById("subcategory-options-data").textContent
    );

    const initialValuesElement = document.getElementById(
        "goal-initial-values"
    );

    const initialValues = initialValuesElement
        ? JSON.parse(initialValuesElement.textContent)
        : null;

    function updateCategories(preserveSelection = false) {
        const petId = petSelect.value;
        const recordType = recordTypeSelect.value;

        categorySelect.innerHTML = "";
        subcategorySelect.innerHTML = "";

        const categoryPlaceholder = document.createElement("option");
        categoryPlaceholder.value = "";
        categoryPlaceholder.textContent = "Select a category";
        categorySelect.appendChild(categoryPlaceholder);

        const subcategoryPlaceholder = document.createElement("option");
        subcategoryPlaceholder.value = "";
        subcategoryPlaceholder.textContent = "Any subcategory";
        subcategorySelect.appendChild(subcategoryPlaceholder);

        subcategorySelect.disabled = true;

        if (!petId || !recordType) {
            categorySelect.disabled = true;
            categoryPlaceholder.textContent =
                "Select a pet and record type first";
            return;
        }

        const categories = petCategories[petId] || [];

        categories.forEach(function (category) {
            const option = document.createElement("option");
            option.value = category;
            option.textContent = category;
            categorySelect.appendChild(option);
        });

        categorySelect.disabled = categories.length === 0;

        if (categories.length === 0) {
            categoryPlaceholder.textContent =
                "No tracking categories available";
        }

        if (preserveSelection && initialValues) {
            categorySelect.value = initialValues.category;
        }
    }

    function updateSubcategories(preserveSelection = false) {
        const recordType = recordTypeSelect.value;
        const category = categorySelect.value;

        subcategorySelect.innerHTML = "";

        const anyOption = document.createElement("option");
        anyOption.value = "";
        anyOption.textContent = "Any subcategory";
        subcategorySelect.appendChild(anyOption);

        if (!recordType || !category) {
            subcategorySelect.disabled = true;
            return;
        }

        const options =
            (subcategoryOptions[recordType] || {})[category] || [];

        options.forEach(function (subcategory) {
            const option = document.createElement("option");
            option.value = subcategory;
            option.textContent = subcategory;
            subcategorySelect.appendChild(option);
        });

        subcategorySelect.disabled = false;

        if (preserveSelection && initialValues) {
            subcategorySelect.value = initialValues.subcategory;
        }
    }

    petSelect.addEventListener("change", function () {
        updateCategories();
        updateSubcategories();
    });

    recordTypeSelect.addEventListener("change", function () {
        updateCategories();
        updateSubcategories();
    });

    categorySelect.addEventListener("change", function () {
        updateSubcategories();
    });

    // Initialize the form and preserve existing values on the edit page.
    updateCategories(Boolean(initialValues));
    updateSubcategories(Boolean(initialValues));

    const startDateInput = document.getElementById("start_date");
    const endDateInput = document.getElementById("end_date");

    endDateInput.min = startDateInput.value;

    startDateInput.addEventListener("change", function () {
        endDateInput.min = startDateInput.value;

        if (
            endDateInput.value &&
            endDateInput.value < startDateInput.value
        ) {
            endDateInput.value = "";
        }
    });

    endDateInput.addEventListener("change", function () {
        if (endDateInput.value) {
            endDateInput.min = startDateInput.value;
        }
    });
});
