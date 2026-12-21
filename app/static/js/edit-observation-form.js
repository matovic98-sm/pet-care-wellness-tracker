document.addEventListener("DOMContentLoaded", function () {
    
    const categorySelect = document.getElementById("category");
    const subcategorySelect = document.getElementById("subcategory");
    const subcategoryData = document.getElementById("subcategory-options");
    const existingSubcategoryData = document.getElementById("existing-subcategory");

    
    const existingMeasurementsElement = document.getElementById("existing-measurements");
    const definitionsElement = document.getElementById("measurement-definitions");
    const entriesContainer = document.getElementById("measurement-entries");
    const addButton = document.getElementById("add-measurement");

    
    const subcategoryOptions = subcategoryData
        ? JSON.parse(subcategoryData.textContent)
        : {};

    const existingSubcategory = existingSubcategoryData
        ? JSON.parse(existingSubcategoryData.textContent)
        : null;

    function updateSubcategories() {
        if (!categorySelect || !subcategorySelect) {
            return;
        }

        const selectedCategory = categorySelect.value;
        const options = subcategoryOptions[selectedCategory] || [];

        subcategorySelect.innerHTML = "";

        subcategorySelect.add(
            new Option("Select a subcategory (optional)", "")
        );

        options.forEach(function (subcategory) {
            subcategorySelect.add(
                new Option(subcategory, subcategory)
            );
        });

       
        if (
            existingSubcategory &&
            !options.includes(existingSubcategory)
        ) {
            subcategorySelect.add(
                new Option(existingSubcategory, existingSubcategory)
            );
        }

        if (
            existingSubcategory &&
            !subcategorySelect.dataset.initialized
        ) {
            subcategorySelect.value = existingSubcategory;
        }

        subcategorySelect.dataset.initialized = "true";
        subcategorySelect.disabled = !selectedCategory;
    }

    if (categorySelect && subcategorySelect) {
        updateSubcategories();

        categorySelect.addEventListener("change", function () {
           
            subcategorySelect.dataset.initialized = "true";
            updateSubcategories();
            subcategorySelect.value = "";
        });
    }

   
    if (!existingMeasurementsElement || !definitionsElement || !entriesContainer || !addButton) {
        return;
    }

    const existingMeasurements = JSON.parse(existingMeasurementsElement.textContent);
    const measurementDefinitions = JSON.parse(definitionsElement.textContent);

    function getRatingLabels(labels) {
        if (labels) {
            try {
                const parsed = JSON.parse(labels);
                if (Array.isArray(parsed) && parsed.length === 5) {
                    return parsed;
                }
            } catch (error) {
                
            }
        }

        return ["Very low", "Low", "Moderate", "High", "Very high"];
    }

    function createValueField(container, type, unit, value = "", ratingLabels = null) {
        container.innerHTML = "";

        if (type === "rating") {
            const select = document.createElement("select");
            select.className = "form-select";
            select.name = "measurement_value[]";
            select.required = true;

            select.add(new Option("Select a rating", ""));

            const labels = getRatingLabels(ratingLabels);

            labels.forEach((label, index) => {
                const rating = index + 1;
                const option = new Option(`${rating} - ${label}`, rating);
                select.add(option);
            });

            if (value !== "" && value !== null) {
                select.value = value;
            }

            container.appendChild(select);
        } else {
            const input = document.createElement("input");
            input.type = "number";
            input.className = "form-control";
            input.name = "measurement_value[]";
            input.step = "any";
            input.required = true;
            input.value = value ?? "";

            if (unit) {
                input.placeholder = `Value (${unit})`;
            }

            container.appendChild(input);
        }
    }

    function addExistingMeasurement(measurement) {
        const entry = document.createElement("div");
        entry.className = "card p-3 mb-3";

        const measurementId = document.createElement("input");
        measurementId.type = "hidden";
        measurementId.name = "measurement_id[]";
        measurementId.value = measurement.id;

        const versionId = document.createElement("input");
        versionId.type = "hidden";
        versionId.name = "measurement_version_id[]";
        versionId.value = measurement.definition_version_id;

        const heading = document.createElement("strong");
        heading.className = "mb-2";
        heading.textContent = measurement.measurement_name;

        const valueLabel = document.createElement("label");
        valueLabel.className = "form-label";
        valueLabel.textContent = "Value";

        const valueContainer = document.createElement("div");
        valueContainer.className = "mb-3";

        const currentValue = measurement.measurement_type === "rating"
            ? measurement.rating_value
            : measurement.numeric_value;

        createValueField(
            valueContainer,
            measurement.measurement_type,
            measurement.unit,
            currentValue,
            measurement.rating_labels
        );

        const label = document.createElement("label");
        label.className = "form-label";
        label.textContent = "Optional label";

        const labelInput = document.createElement("input");
        labelInput.type = "text";
        labelInput.className = "form-control mb-3";
        labelInput.name = "measurement_label[]";
        labelInput.maxLength = 100;
        labelInput.placeholder = "Example: Morning or Evening";
        labelInput.value = measurement.measurement_label || "";

        const removeButton = document.createElement("button");
        removeButton.type = "button";
        removeButton.className = "btn btn-outline-secondary btn-sm align-self-start";
        removeButton.textContent = "Remove";
        removeButton.addEventListener("click", function () {
            entry.remove();
        });

        entry.append(
            measurementId,
            versionId,
            heading,
            valueLabel,
            valueContainer,
            label,
            labelInput,
            removeButton
        );

        entriesContainer.appendChild(entry);
    }

    function addNewMeasurement() {
        const entry = document.createElement("div");
        entry.className = "card p-3 mb-3";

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

        measurementDefinitions.forEach(function (definition) {
            const option = new Option(definition.name, definition.version_id);
            option.dataset.type = definition.measurement_type;
            option.dataset.unit = definition.unit || "";
            option.dataset.ratingLabels = definition.rating_labels || "";
            definitionSelect.add(option);
        });

        const valueLabel = document.createElement("label");
        valueLabel.className = "form-label";
        valueLabel.textContent = "Value";

        const valueContainer = document.createElement("div");
        valueContainer.className = "mb-3";

        const label = document.createElement("label");
        label.className = "form-label";
        label.textContent = "Optional label";

        const labelInput = document.createElement("input");
        labelInput.type = "text";
        labelInput.className = "form-control mb-3";
        labelInput.name = "measurement_label[]";
        labelInput.maxLength = 100;
        labelInput.placeholder = "Example: Morning or Evening";

        definitionSelect.addEventListener("change", function () {
            const selectedOption = definitionSelect.options[definitionSelect.selectedIndex];

            versionId.value = definitionSelect.value;

            if (!definitionSelect.value) {
                valueContainer.innerHTML = "";
                return;
            }

            createValueField(
                valueContainer,
                selectedOption.dataset.type,
                selectedOption.dataset.unit,
                "",
                selectedOption.dataset.ratingLabels
            );
        });

        const removeButton = document.createElement("button");
        removeButton.type = "button";
        removeButton.className = "btn btn-outline-secondary btn-sm align-self-start";
        removeButton.textContent = "Remove";
        removeButton.addEventListener("click", function () {
            entry.remove();
        });

        entry.append(
            measurementId,
            versionId,
            definitionLabel,
            definitionSelect,
            valueLabel,
            valueContainer,
            label,
            labelInput,
            removeButton
        );

        entriesContainer.appendChild(entry);
    }

    existingMeasurements.forEach(addExistingMeasurement);

    addButton.addEventListener("click", addNewMeasurement);
});
