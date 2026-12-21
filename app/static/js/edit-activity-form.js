document.addEventListener("DOMContentLoaded", function () {
    const measurementData = document.getElementById("measurement-definitions");
    const measurementEntries = document.getElementById("measurement-entries");
    const addMeasurementButton = document.getElementById("add-measurement");

    const subcategoryData = document.getElementById("subcategory-options");
    const existingSubcategoryData = document.getElementById("existing-subcategory");
    const categorySelect = document.getElementById("activity_type");
    const subcategorySelect = document.getElementById("subcategory");

    // Subcategory functionality
    if (
        subcategoryData &&
        existingSubcategoryData &&
        categorySelect &&
        subcategorySelect
    ) {
        const subcategoryOptions = JSON.parse(subcategoryData.textContent);
        const existingSubcategory = JSON.parse(
            existingSubcategoryData.textContent
        );

        function updateSubcategories(preserveSelection = false) {
            const previousValue = preserveSelection
                ? subcategorySelect.value
                : "";

            const selectedCategory = categorySelect.value;
            const options = subcategoryOptions[selectedCategory] || [];

            subcategorySelect.innerHTML = "";

            subcategorySelect.add(
                new Option("No subcategory selected", "")
            );

            options.forEach(subcategory => {
                subcategorySelect.add(
                    new Option(subcategory, subcategory)
                );
            });

            if (
                preserveSelection &&
                options.includes(previousValue)
            ) {
                subcategorySelect.value = previousValue;
            }
        }

        updateSubcategories();

        if (existingSubcategory) {
            if (
                !subcategoryOptions[categorySelect.value]?.includes(
                    existingSubcategory
                )
            ) {
                subcategorySelect.add(
                    new Option(existingSubcategory, existingSubcategory)
                );
            }

            subcategorySelect.value = existingSubcategory;
        }

        categorySelect.addEventListener("change", function () {
            updateSubcategories();
        });
    }

    // Measurement functionality
    if (!measurementData || !measurementEntries || !addMeasurementButton) {
        return;
    }

    const measurementDefinitions = JSON.parse(measurementData.textContent);

    function addMeasurementEntry() {
        const entry = document.createElement("div");
        entry.className = "border rounded p-3 mb-3 measurement-entry";

        const measurementId = document.createElement("input");
        measurementId.type = "hidden";
        measurementId.name = "measurement_id[]";
        measurementId.value = "";

        const versionId = document.createElement("input");
        versionId.type = "hidden";
        versionId.name = "measurement_version_id[]";
        versionId.value = "";

        const definitionLabel = document.createElement("label");
        definitionLabel.className = "form-label";
        definitionLabel.textContent = "Measurement";

        const definitionSelect = document.createElement("select");
        definitionSelect.className = "form-select mb-3";
        definitionSelect.required = true;

        definitionSelect.add(new Option("Select a measurement", ""));

        measurementDefinitions.forEach(definition => {
            const option = new Option(
                definition.name,
                definition.version_id
            );

            option.dataset.type = definition.measurement_type;
            option.dataset.unit = definition.unit || "";

            definitionSelect.add(option);
        });

        const valueContainer = document.createElement("div");
        valueContainer.className = "mb-3";

        const labelContainer = document.createElement("div");
        labelContainer.className = "mb-3";

        const measurementLabel = document.createElement("label");
        measurementLabel.className = "form-label";
        measurementLabel.textContent = "Optional label";

        const labelInput = document.createElement("input");
        labelInput.type = "text";
        labelInput.name = "measurement_label[]";
        labelInput.className = "form-control";
        labelInput.maxLength = 100;
        labelInput.placeholder = "e.g., Before Feeding";

        definitionSelect.addEventListener("change", function () {
            valueContainer.innerHTML = "";
            versionId.value = definitionSelect.value;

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

        labelContainer.appendChild(measurementLabel);
        labelContainer.appendChild(labelInput);

        const removeButton = document.createElement("button");
        removeButton.type = "button";
        removeButton.className = "btn btn-outline-danger btn-sm";
        removeButton.textContent = "Remove Measurement";
        removeButton.addEventListener("click", function () {
            entry.remove();
        });

        entry.appendChild(measurementId);
        entry.appendChild(versionId);
        entry.appendChild(definitionLabel);
        entry.appendChild(definitionSelect);
        entry.appendChild(valueContainer);
        entry.appendChild(labelContainer);
        entry.appendChild(removeButton);

        measurementEntries.appendChild(entry);
    }

    measurementEntries.addEventListener("click", function (event) {
        if (event.target.classList.contains("remove-measurement")) {
            event.target.closest(".measurement-entry").remove();
        }
    });

    addMeasurementButton.addEventListener("click", addMeasurementEntry);
});
