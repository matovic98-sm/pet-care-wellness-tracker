document.addEventListener("DOMContentLoaded", function () {
    const petSelect = document.getElementById("pet_id");
    const categorySelect = document.getElementById("activity_type");
    const subcategorySelect = document.getElementById("subcategory");
    const newSubcategorySection = document.getElementById("new-subcategory-section");
    const newSubcategoryInput = document.getElementById("new_subcategory");
    const titleInput = document.getElementById("title");
    const titleList = document.getElementById("saved-activity-titles");

    const categoryData = document.getElementById("pet-categories");
    const titleData = document.getElementById("saved-titles");
    const subcategoryData = document.getElementById("subcategory-options");
    const predefinedCategoryData = document.getElementById(
        "categories-with-predefined-subcategories"
    );
    const measurementData = document.getElementById("measurement-definitions");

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

    const measurementEntries = document.getElementById("measurement-entries");
    const addMeasurementButton = document.getElementById("add-measurement");

    function normalizeCategory(category) {
        const aliases = {
            "Cleaning & Hygiene": "Cleaning & Habitat Maintenance",
            "Supply Tracking": "Supplies & Product Tracking",
            "Medication & Preventive Care": "Medication & Preventative Care"
        };

        return aliases[category] || category;
    }

    function getAvailableMeasurements() {
        const selectedCategory = normalizeCategory(categorySelect.value);

        if (!selectedCategory) {
            return [];
        }

        return measurementDefinitions.filter(definition => {
            // Older measurements without applicability mappings
            // remain available according to their existing availability.
            if (definition.legacy) {
                return (
                    definition.availability === "activity" ||
                    definition.availability === "both"
                );
            }

            return definition.categories.includes(selectedCategory);
        });
    }

    function updateMeasurementOptions() {
        if (!measurementEntries) {
            return;
        }

        const availableMeasurements = getAvailableMeasurements();

        measurementEntries
            .querySelectorAll(".measurement-entry")
            .forEach(entry => {
                const definitionSelect = entry.querySelector(
                    'select[name="measurement_version_id[]"]'
                );

                if (!definitionSelect) {
                    return;
                }

                const previousValue = definitionSelect.value;

                definitionSelect.innerHTML = "";

                definitionSelect.add(
                    new Option(
                        categorySelect.value
                            ? "Select a measurement"
                            : "Select a pet and category first",
                        ""
                    )
                );

                availableMeasurements.forEach(definition => {
                    const option = new Option(
                        definition.name,
                        definition.version_id
                    );

                    option.dataset.type = definition.measurement_type;
                    option.dataset.unit = definition.unit || "";

                    definitionSelect.add(option);
                });

                const stillAvailable = availableMeasurements.some(
                    definition =>
                        String(definition.version_id) === previousValue
                );

                if (stillAvailable) {
                    definitionSelect.value = previousValue;
                } else {
                    definitionSelect.value = "";

                    const valueContainer = entry.querySelector(
                        ".measurement-value-container"
                    );

                    if (valueContainer) {
                        valueContainer.innerHTML = "";
                    }
                }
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
            updateMeasurementOptions();
            return;
        }

        if (categories.length === 0) {
            categorySelect.add(
                new Option("No tracking categories available", "")
            );
            categorySelect.disabled = true;
            updateSubcategories();
            updateTitles();
            updateMeasurementOptions();
            return;
        }

        categorySelect.add(new Option("Select a category", ""));

        categories.forEach(category => {
            categorySelect.add(new Option(category, category));
        });

        categorySelect.disabled = false;
        updateSubcategories();
        updateTitles();
        updateMeasurementOptions();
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

    function addMeasurementEntry(selectedVersionId = "") {
        if (!measurementEntries) {
            return;
        }

        const entry = document.createElement("div");
        entry.className = "border rounded p-3 mb-3 measurement-entry";

        const definitionLabel = document.createElement("label");
        definitionLabel.className = "form-label";
        definitionLabel.textContent = "Measurement";

        const definitionSelect = document.createElement("select");
        definitionSelect.className = "form-select mb-3";
        definitionSelect.name = "measurement_version_id[]";
        definitionSelect.required = true;

        const valueContainer = document.createElement("div");
        valueContainer.className =
            "mb-3 measurement-value-container";

        const labelContainer = document.createElement("div");
        labelContainer.className = "mb-2";

        const measurementLabel = document.createElement("label");
        measurementLabel.className = "form-label";
        measurementLabel.textContent = "Optional label";

        const labelInput = document.createElement("input");
        labelInput.type = "text";
        labelInput.name = "measurement_label[]";
        labelInput.className = "form-control";
        labelInput.maxLength = 100;
        labelInput.placeholder = "e.g., Before Feeding";

        const removeButton = document.createElement("button");
        removeButton.type = "button";
        removeButton.className = "btn btn-outline-danger btn-sm";
        removeButton.textContent = "Remove Measurement";

        labelContainer.appendChild(measurementLabel);
        labelContainer.appendChild(labelInput);

        definitionSelect.addEventListener("change", function () {
            valueContainer.innerHTML = "";

            const selectedOption =
                definitionSelect.options[definitionSelect.selectedIndex];

            const type = selectedOption.dataset.type;
            const unit = selectedOption.dataset.unit;

            if (!type) {
                return;
            }

            const valueLabel = document.createElement("label");
            valueLabel.className = "form-label";
            valueLabel.textContent = type === "rating"
                ? "Rating"
                : unit ? `Value (${unit})` : "Value";

            valueContainer.appendChild(valueLabel);

            if (type === "rating") {
                const ratingSelect = document.createElement("select");
                ratingSelect.name = "measurement_value[]";
                ratingSelect.className = "form-select";
                ratingSelect.required = true;

                ratingSelect.add(new Option("Select a rating", ""));
                [
                    "1 - Very low",
                    "2 - Low",
                    "3 - Moderate",
                    "4 - High",
                    "5 - Very high"
                ].forEach((label, index) => {
                    ratingSelect.add(
                        new Option(label, String(index + 1))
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

                valueContainer.appendChild(numericInput);
            }
        });

        removeButton.addEventListener("click", function () {
            entry.remove();
        });

        entry.appendChild(definitionLabel);
        entry.appendChild(definitionSelect);
        entry.appendChild(valueContainer);
        entry.appendChild(labelContainer);
        entry.appendChild(removeButton);

        measurementEntries.appendChild(entry);

        updateMeasurementOptions();

        if (selectedVersionId) {
            const matchingOption = Array.from(
                definitionSelect.options
            ).find(option => option.value === selectedVersionId);

            if (matchingOption) {
                definitionSelect.value = selectedVersionId;
                definitionSelect.dispatchEvent(new Event("change"));
            }
        }
    }

    petSelect.addEventListener("change", updateCategories);

    categorySelect.addEventListener("change", function () {
        updateSubcategories();
        updateTitles();
        updateMeasurementOptions();
    });

    if (addMeasurementButton) {
        addMeasurementButton.addEventListener(
            "click",
            () => addMeasurementEntry()
        );
    }

    const params = new URLSearchParams(window.location.search);
    const measurementId = params.get("measurement_id");

    if (measurementId) {
        addMeasurementEntry(measurementId);
    }

    updateCategories();
});
