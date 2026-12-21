document.addEventListener("DOMContentLoaded", function () {
    const petSelect = document.getElementById("pet_id");
    const categorySelect = document.getElementById("category");
    const subcategorySelect = document.getElementById("subcategory");
    const titleList = document.getElementById("saved-observation-titles");

    const categoryData = document.getElementById("pet-categories");
    const titleData = document.getElementById("saved-titles");
    const subcategoryData = document.getElementById("subcategory-options");
    const predefinedCategoryData = document.getElementById(
        "categories-with-predefined-subcategories"
    );
    const measurementData = document.getElementById("measurement-definitions");

    const newSubcategorySection = document.getElementById(
        "new-subcategory-section"
    );
    const newSubcategoryInput = document.getElementById("new_subcategory");

    const measurementEntries = document.getElementById("measurement-entries");
    const addMeasurementButton = document.getElementById("add-measurement");

    if (!petSelect || !categorySelect || !categoryData) {
        return;
    }

    const petCategories = JSON.parse(categoryData.textContent);
    const savedTitles = titleData
        ? JSON.parse(titleData.textContent)
        : {};

    const subcategoryOptions = subcategoryData
        ? JSON.parse(subcategoryData.textContent)
        : {};

    const categoriesWithPredefinedSubcategories = predefinedCategoryData
        ? JSON.parse(predefinedCategoryData.textContent)
        : [];

    const measurementDefinitions = measurementData
        ? JSON.parse(measurementData.textContent)
        : [];

    function normalizeCategory(category) {
        const aliases = {
            "Medication & Preventive Care":
                "Medication & Preventative Care",
            "Cleaning & Hygiene":
                "Cleaning & Habitat Maintenance",
            "Supply Tracking":
                "Supplies & Product Tracking"
        };

        return aliases[category] || category;
    }

    function getAvailableMeasurements() {
        const selectedCategory = normalizeCategory(categorySelect.value);

        if (!selectedCategory) {
            return [];
        }

        return measurementDefinitions.filter(definition => {
            // Weight is only available for Weight & Measurements observations.
            if (
                definition.name.trim().toLowerCase() === "weight" &&
                selectedCategory !== "Weight & Measurements"
            ) {
                return false;
            }

            // Older definitions without applicability mappings use availability.
            if (definition.legacy) {
                return (
                    definition.availability === "observation" ||
                    definition.availability === "both"
                );
            }

            // New definitions must explicitly apply to this category.
            const applicableCategories = (definition.categories || [])
                .map(normalizeCategory);

            return applicableCategories.includes(selectedCategory);
        });
    }

    function updateSubcategories() {
        const selectedCategory = categorySelect.value;

        if (newSubcategorySection) {
            const hasPredefinedSubcategories =
                categoriesWithPredefinedSubcategories.includes(selectedCategory);

            newSubcategorySection.hidden =
                !selectedCategory || hasPredefinedSubcategories;

            if (hasPredefinedSubcategories && newSubcategoryInput) {
                newSubcategoryInput.value = "";
            }
        }

        if (!subcategorySelect) {
            return;
        }

        subcategorySelect.innerHTML = "";

        if (!selectedCategory) {
            subcategorySelect.add(
                new Option("Select a category first", "")
            );
            subcategorySelect.disabled = true;
            return;
        }

        const options = subcategoryOptions[selectedCategory] || [];

        subcategorySelect.add(
            new Option("Select a subcategory (optional)", "")
        );

        options.forEach(subcategory => {
            subcategorySelect.add(
                new Option(subcategory, subcategory)
            );
        });

        subcategorySelect.disabled = false;
    }

    function updateCategories() {
        const selectedPet = petSelect.value;
        const categories = petCategories[selectedPet] || [];

        categorySelect.innerHTML = "";

        if (!selectedPet) {
            categorySelect.add(new Option("Select a pet first", ""));
            categorySelect.disabled = true;
            updateSubcategories();
            updateTitles();
            return;
        }

        if (categories.length === 0) {
            categorySelect.add(
                new Option("No tracking categories available", "")
            );
            categorySelect.disabled = true;
            updateSubcategories();
            updateTitles();
            return;
        }

        categorySelect.add(new Option("Select a category", ""));

        categories.forEach(category => {
            categorySelect.add(new Option(category, category));
        });

        categorySelect.disabled = false;
        updateSubcategories();
        updateTitles();
    }

    function updateTitles() {
        if (!titleList) {
            return;
        }

        titleList.innerHTML = "";

        const selectedCategory = categorySelect.value;
        const titles = savedTitles[selectedCategory] || [];

        titles.forEach(title => {
            titleList.appendChild(new Option(title));
        });
    }

    function updateMeasurementOptions(definitionSelect) {
        const previousValue = definitionSelect.value;
        const availableDefinitions = getAvailableMeasurements();

        definitionSelect.innerHTML = "";
        definitionSelect.add(new Option("Select a measurement", ""));

        availableDefinitions.forEach(definition => {
            const option = new Option(
                `${definition.name} (${definition.measurement_type === "numeric" ? "Numerical" : "Rating"})`,
                definition.version_id
            );

            definitionSelect.appendChild(option);
        });

        const selectionStillAvailable = availableDefinitions.some(
            definition => String(definition.version_id) === previousValue
        );

        if (selectionStillAvailable) {
            definitionSelect.value = previousValue;
        } else {
            definitionSelect.value = "";
            definitionSelect.nextElementSibling.innerHTML = "";
        }
    }

    function addMeasurementEntry(selectedVersionId = "") {
        if (!measurementEntries) {
            return;
        }

        const entry = document.createElement("div");
        entry.className = "border rounded p-3 mb-3";

        const definitionSelect = document.createElement("select");
        definitionSelect.className = "form-select mb-2";
        definitionSelect.name = "measurement_version_id[]";
        definitionSelect.required = true;
        definitionSelect.innerHTML =
            '<option value="">Select a measurement</option>';

        getAvailableMeasurements().forEach(definition => {
            const option = new Option(
                `${definition.name} (${definition.measurement_type === "numeric" ? "Numerical" : "Rating"})`,
                definition.version_id
            );

            definitionSelect.appendChild(option);
        });

        const valueContainer = document.createElement("div");
        valueContainer.className = "mb-2";

        const labelInput = document.createElement("input");
        labelInput.type = "text";
        labelInput.name = "measurement_label[]";
        labelInput.className = "form-control";
        labelInput.maxLength = 100;
        labelInput.placeholder = "Optional label (e.g., Morning or Evening)";

        const removeButton = document.createElement("button");
        removeButton.type = "button";
        removeButton.className = "btn btn-outline-secondary btn-sm mt-2";
        removeButton.textContent = "Remove Measurement";

        definitionSelect.addEventListener("change", function () {
            valueContainer.innerHTML = "";

            const selectedDefinition = measurementDefinitions.find(
                definition =>
                    String(definition.version_id) === definitionSelect.value
            );

            if (!selectedDefinition) {
                return;
            }

            if (selectedDefinition.measurement_type === "rating") {
                const ratingSelect = document.createElement("select");
                ratingSelect.name = "measurement_value[]";
                ratingSelect.className = "form-select";
                ratingSelect.required = true;

                ratingSelect.add(new Option("Select a rating", ""));

                const labels = selectedDefinition.rating_labels
                    ? JSON.parse(selectedDefinition.rating_labels)
                    : ["Very low", "Low", "Moderate", "High", "Very high"];

                labels.forEach((label, index) => {
                    ratingSelect.add(
                        new Option(`${index + 1} - ${label}`, index + 1)
                    );
                });

                valueContainer.appendChild(ratingSelect);
            } else {
                const numericInput = document.createElement("input");
                numericInput.type = "number";
                numericInput.name = "measurement_value[]";
                numericInput.className = "form-control";
                numericInput.step = "any";
                numericInput.required = true;
                numericInput.placeholder = "Enter a numerical value";

                valueContainer.appendChild(numericInput);
            }
        });

        removeButton.addEventListener("click", function () {
            entry.remove();
        });

        entry.appendChild(definitionSelect);
        entry.appendChild(valueContainer);
        entry.appendChild(labelInput);
        entry.appendChild(removeButton);

        measurementEntries.appendChild(entry);

        if (selectedVersionId) {
            definitionSelect.value = selectedVersionId;
            definitionSelect.dispatchEvent(new Event("change"));
        }
    }

    if (addMeasurementButton) {
        addMeasurementButton.addEventListener("click", function () {
            addMeasurementEntry();
        });
    }

    petSelect.addEventListener("change", updateCategories);

    categorySelect.addEventListener("change", function () {
        updateSubcategories();
        updateTitles();

        if (measurementEntries) {
            const definitionSelects = measurementEntries.querySelectorAll(
                'select[name="measurement_version_id[]"]'
            );

            definitionSelects.forEach(updateMeasurementOptions);
        }
    });

    const params = new URLSearchParams(window.location.search);
    const measurementId = params.get("measurement_id");

    if (measurementId) {
        addMeasurementEntry(measurementId);
    }

    updateCategories();
});
