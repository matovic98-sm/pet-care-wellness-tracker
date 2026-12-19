document.addEventListener("DOMContentLoaded", function () {
    const petSelect = document.getElementById("pet_id");
    const categorySelect = document.getElementById("category");
    const categoryData = document.getElementById("pet-categories");

    const reminderForm = document.getElementById("reminder-form-element");
    const createReminderUrl = reminderForm.action;
    const reminderSubmit = document.getElementById("reminder-submit");
    const cancelEditButton = document.getElementById("reminder-cancel-edit");
    const occurrenceIdInput = document.getElementById("reminder-occurrence-id");
    const editScopeInput = document.getElementById("reminder-edit-scope");
    const editOptions = document.getElementById("reminder-edit-options");

    const titleInput = document.getElementById("reminder-title");
    const descriptionInput = document.getElementById("reminder-description");
    const dateInput = document.getElementById("reminder-date");
    const timeInput = document.getElementById("reminder-time");
    const recurrenceSelect = document.getElementById("reminder-recurrence");

    if (!petSelect || !categorySelect || !categoryData) {
        return;
    }

    const petCategories = JSON.parse(categoryData.textContent);

    function updateCategories(selectedCategory = "") {
        const selectedPet = petSelect.value;
        const categories = petCategories[selectedPet] || [];

        categorySelect.innerHTML = "";
        categorySelect.add(new Option("No category", ""));

        if (!selectedPet) {
            categorySelect.disabled = true;
            return;
        }

        categories.forEach(category => {
            categorySelect.add(new Option(category, category));
        });

        categorySelect.disabled = false;
        categorySelect.value = selectedCategory;
    }

    petSelect.addEventListener("change", function () {
        updateCategories();
    });

    function resetReminderForm() {
        reminderForm.action = createReminderUrl;
        reminderForm.reset();

        occurrenceIdInput.value = "";
        editScopeInput.value = "";

        document.getElementById("edit-this-occurrence").checked = true;

        editOptions.classList.add("d-none");
        cancelEditButton.classList.add("d-none");

        reminderSubmit.innerHTML =
            '<i class="bi bi-plus-circle me-2"></i> Create Reminder';

        updateCategories();

        const reminderFormSection = document.getElementById("reminder-form");
        const collapse = bootstrap.Collapse.getOrCreateInstance(
            reminderFormSection,
            { toggle: false }
        );

        collapse.hide();
    }

    cancelEditButton.addEventListener("click", resetReminderForm);

    document.addEventListener("edit-reminder", function (event) {
        const reminder = event.detail;

        reminderForm.action = `/reminders/${reminder.id}/edit`;

        occurrenceIdInput.value = reminder.id;
        editScopeInput.value = "this";

        petSelect.value = reminder.pet_id;
        updateCategories(reminder.event_type);

        titleInput.value = reminder.title || "";
        descriptionInput.value = reminder.description || "";
        dateInput.value = reminder.event_date;
        timeInput.value = reminder.event_time;
        recurrenceSelect.value = reminder.recurrence || "none";

        editOptions.classList.toggle(
            "d-none",
            reminder.recurrence === "none"
        );

        document.getElementById("edit-this-occurrence").checked = true;

        reminderSubmit.innerHTML =
            '<i class="bi bi-check-circle me-2"></i> Save Changes';

        cancelEditButton.classList.remove("d-none");

        const reminderFormSection = document.getElementById("reminder-form");
        const collapse = bootstrap.Collapse.getOrCreateInstance(
            reminderFormSection,
            { toggle: false }
        );

        collapse.show();

        reminderFormSection.scrollIntoView({
            behavior: "smooth",
            block: "start"
        });
    });

    updateCategories();
});
