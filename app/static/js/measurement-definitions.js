document.addEventListener("DOMContentLoaded", function () {
    const typeSelect = document.getElementById("measurement_type");
    const unitContainer = document.getElementById("unit-container");

    const activityCheckbox = document.getElementById("record-activity");
    const observationCheckbox = document.getElementById("record-observation");

    const activityGroup = document.getElementById("activity-categories-group");
    const observationGroup = document.getElementById("observation-categories-group");

    function updateUnitField() {
        if (!typeSelect || !unitContainer) {
            return;
        }

        unitContainer.style.display =
            typeSelect.value === "rating" ? "none" : "block";
    }

    function updateApplicabilityVisibility() {
        if (!activityCheckbox || !observationCheckbox) {
            return;
        }

        activityGroup.hidden = !activityCheckbox.checked;
        observationGroup.hidden = !observationCheckbox.checked;
    }

    if (typeSelect) {
        typeSelect.addEventListener("change", updateUnitField);
        updateUnitField();
    }

    if (activityCheckbox && observationCheckbox) {
        activityCheckbox.addEventListener("change", updateApplicabilityVisibility);
        observationCheckbox.addEventListener("change", updateApplicabilityVisibility);

        updateApplicabilityVisibility();
    }
});
