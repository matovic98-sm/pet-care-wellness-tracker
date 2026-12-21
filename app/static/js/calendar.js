document.addEventListener("DOMContentLoaded", function () {
    const calendarGrid = document.getElementById("calendar-grid");
    const monthHeading = document.getElementById("calendar-month");
    const previousMonthButton = document.getElementById("previous-month");
    const nextMonthButton = document.getElementById("next-month");
    const petFilter = document.getElementById("pet-filter");
    const eventFilters = document.querySelectorAll(".event-filter");
    const selectedDateHeading = document.getElementById("selected-date-heading");
    const selectedDateEvents = document.getElementById("selected-date-events");

    const events = JSON.parse(
        document.getElementById("calendar-events").textContent
    );

    const pets = JSON.parse(
        document.getElementById("calendar-pets").textContent
    );

    const petColors = [
        "#4776A8",
        "#3F8765",
        "#B87537",
        "#8665A8",
        "#B45D75",
        "#478F91",
        "#8A7945",
        "#68768D"
    ];

    const petColorMap = {};

    pets.forEach((pet, index) => {
        petColorMap[pet.id] = petColors[index % petColors.length];
    });

    const today = new Date();
    let displayedYear = today.getFullYear();
    let displayedMonth = today.getMonth();
    let selectedDate = null;

    function getFilteredEvents() {
        const selectedPet = petFilter.value;

        const enabledTypes = Array.from(eventFilters)
            .filter(filter => filter.checked)
            .map(filter => filter.value);

        return events.filter(event => {
            const matchesPet =
                selectedPet === "all" ||
                String(event.pet_id) === selectedPet;

            const matchesType = enabledTypes.includes(event.event_category);

            return matchesPet && matchesType;
        });
    }

    function getEventsForDate(date) {
        return getFilteredEvents()
            .filter(event => event.event_date === date)
            .sort((a, b) => {
                const importanceDifference =
                    Number(b.is_important || 0) - Number(a.is_important || 0);

                if (importanceDifference !== 0) {
                    return importanceDifference;
                }

                const categoryDifference = String(a.event_type || "").localeCompare(
                    String(b.event_type || ""),
                    undefined,
                    { sensitivity: "base" }
                );

                if (categoryDifference !== 0) {
                    return categoryDifference;
                }

                return a.pet_name.localeCompare(
                    b.pet_name,
                    undefined,
                    { sensitivity: "base" }
                );
            });
    }

    function renderPetLegend() {
        const petLegend = document.getElementById("pet-legend");

        petLegend.innerHTML = "";

        pets.forEach(pet => {
            const legendItem = document.createElement("div");
            legendItem.className = "pet-legend-item";

            const dot = document.createElement("span");
            dot.className = "pet-legend-dot";
            dot.style.backgroundColor = petColorMap[pet.id];

            const name = document.createElement("span");
            name.textContent = pet.name;

            legendItem.appendChild(dot);
            legendItem.appendChild(name);
            petLegend.appendChild(legendItem);
        });
    }

    function formatDate(year, month, day) {
        const monthString = String(month + 1).padStart(2, "0");
        const dayString = String(day).padStart(2, "0");

        return `${year}-${monthString}-${dayString}`;
    }

    function getCalendarEventLabel(event) {
        if (event.event_category === "reminder") {
            return event.title || "Reminder";
        }

        return event.subcategory || event.event_type || event.title || "Entry";
    }

    function renderCalendar() {
        const firstDay = new Date(displayedYear, displayedMonth, 1).getDay();
        const daysInMonth = new Date(
            displayedYear,
            displayedMonth + 1,
            0
        ).getDate();

        monthHeading.textContent = new Date(
            displayedYear,
            displayedMonth
        ).toLocaleDateString("en-US", {
            month: "long",
            year: "numeric"
        });

        calendarGrid.innerHTML = "";

        const weekdays = ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"];

        weekdays.forEach(day => {
            const weekday = document.createElement("div");
            weekday.className = "calendar-weekday";
            weekday.textContent = day;
            calendarGrid.appendChild(weekday);
        });

        for (let i = 0; i < firstDay; i++) {
            const emptyDay = document.createElement("div");
            emptyDay.className = "calendar-day empty";
            calendarGrid.appendChild(emptyDay);
        }

        for (let day = 1; day <= daysInMonth; day++) {
            const dateString = formatDate(
                displayedYear,
                displayedMonth,
                day
            );

            const dateCell = document.createElement("button");
            dateCell.type = "button";
            dateCell.className = "calendar-day";

            const number = document.createElement("div");
            number.className = "calendar-day-number";
            number.textContent = day;

            dateCell.appendChild(number);

            const currentEvents = getEventsForDate(dateString);

            if (currentEvents.length > 0) {
                const labels = document.createElement("div");
                labels.className = "calendar-event-labels";

                currentEvents.slice(0, 2).forEach(event => {
                    const label = document.createElement("span");

                    label.className =
                        `calendar-event-label ${event.event_category}`;

                    const eventLabel = getCalendarEventLabel(event);

                    label.title = Number(event.is_important) === 1
                        ? `Important: ${eventLabel} - ${event.pet_name}`
                        : `${eventLabel} - ${event.pet_name}`;

                    const petMarker = document.createElement("span");
                    petMarker.className =
                        `calendar-pet-marker ${event.event_category}`;
                    petMarker.style.backgroundColor = petColorMap[event.pet_id];

                    label.appendChild(petMarker);

                    if (Number(event.is_important) === 1) {
                        const star = document.createElement("span");
                        star.className = "calendar-important-star";
                        star.textContent = "★";
                        label.appendChild(star);
                    }

                    const category = document.createElement("span");
                    category.className = "calendar-event-category";
                    category.textContent = eventLabel;

                    label.appendChild(category);
                    labels.appendChild(label);
                });

                if (currentEvents.length > 2) {
                    const more = document.createElement("span");
                    more.className = "calendar-event-more";
                    more.textContent = `+${currentEvents.length - 2} more`;

                    labels.appendChild(more);
                }

                dateCell.appendChild(labels);
            }

            if (
                displayedYear === today.getFullYear() &&
                displayedMonth === today.getMonth() &&
                day === today.getDate()
            ) {
                dateCell.classList.add("today");
            }

            if (selectedDate === dateString) {
                dateCell.classList.add("selected");
            }

            dateCell.addEventListener("click", function () {
                selectedDate = dateString;
                renderCalendar();
                renderSelectedDateEvents();
            });

            calendarGrid.appendChild(dateCell);
        }
    }

    function renderSelectedDateEvents() {
        if (!selectedDate) {
            selectedDateHeading.textContent = "Select a Date";
            selectedDateEvents.innerHTML = `
                <p class="text-muted mb-0">
                    Select a date on the calendar to view its events.
                </p>
            `;
            return;
        }

        const dateParts = selectedDate.split("-").map(Number);
        const dateObject = new Date(
            dateParts[0],
            dateParts[1] - 1,
            dateParts[2]
        );

        selectedDateHeading.textContent = dateObject.toLocaleDateString(
            "en-US",
            {
                weekday: "long",
                month: "long",
                day: "numeric",
                year: "numeric"
            }
        );

        const dateEvents = getEventsForDate(selectedDate);

        if (dateEvents.length === 0) {
            selectedDateEvents.innerHTML = `
                <p class="text-muted mb-0">
                    No events recorded for this date.
                </p>
            `;
            return;
        }

        selectedDateEvents.innerHTML = "";

        dateEvents.forEach(event => {
            const eventCard = document.createElement("div");
            eventCard.className = `calendar-event-item ${event.event_category}`;

            const titleRow = document.createElement("div");
            titleRow.className = "d-flex justify-content-between align-items-start gap-2";

            const title = document.createElement("h3");
            title.className = "mb-1";

            const displayTitle = event.title
                ? event.event_category === "reminder"
                    ? event.event_type
                        ? `${event.title} — ${event.event_type}`
                        : event.title
                    : event.title
                : event.event_type || "Reminder";

            title.textContent = Number(event.is_important) === 1
                ? `★ ${displayTitle} (Important)`
                : displayTitle;

            titleRow.appendChild(title);

            if (event.event_category === "reminder") {
                if (event.status === "scheduled") {
                    const reminderButtons = document.createElement("div");
                    reminderButtons.className = "d-flex flex-wrap gap-2";

                    const editButton = document.createElement("button");
                    editButton.type = "button";
                    editButton.className = "btn btn-sm btn-outline-secondary";
                    editButton.innerHTML = '<i class="bi bi-pencil"></i> Edit';

                    editButton.addEventListener("click", function () {
                        document.dispatchEvent(
                            new CustomEvent("edit-reminder", {
                                detail: event
                            })
                        );
                    });

                    const completeButton = document.createElement("button");
                    completeButton.type = "button";
                    completeButton.className = "btn btn-sm btn-outline-success";
                    completeButton.innerHTML = '<i class="bi bi-check-circle"></i> Complete';

                    completeButton.addEventListener("click", function () {
                        if (confirm("Mark this reminder as completed?")) {
                            const form = document.createElement("form");
                            form.method = "POST";
                            form.action = `/reminders/${event.id}/complete`;

                            document.body.appendChild(form);
                            form.submit();
                        }
                    });

                    reminderButtons.appendChild(editButton);
                    reminderButtons.appendChild(completeButton);

                    const deleteButton = document.createElement("button");
                    deleteButton.type = "button";
                    deleteButton.className = "btn btn-sm btn-outline-danger";
                    deleteButton.innerHTML = '<i class="bi bi-trash"></i> Delete';

                    deleteButton.addEventListener("click", function () {
                        if (confirm("Are you sure you want to delete this reminder?")) {
                            const form = document.createElement("form");
                            form.method = "POST";
                            form.action = `/reminders/${event.id}/delete`;

                            const scopeInput = document.createElement("input");
                            scopeInput.type = "hidden";
                            scopeInput.name = "delete_scope";
                            scopeInput.value = "this";

                            form.appendChild(scopeInput);
                            document.body.appendChild(form);
                            form.submit();
                        }
                    });

                    reminderButtons.appendChild(deleteButton);

                    if (event.recurrence !== "none") {
                        const deleteFutureButton = document.createElement("button");
                        deleteFutureButton.type = "button";
                        deleteFutureButton.className = "btn btn-sm btn-outline-danger";
                        deleteFutureButton.innerHTML =
                            '<i class="bi bi-trash3"></i> Delete Future';

                        deleteFutureButton.addEventListener("click", function () {
                            if (confirm(
                                "Delete all future scheduled occurrences of this reminder?"
                            )) {
                                const form = document.createElement("form");
                                form.method = "POST";
                                form.action = `/reminders/${event.id}/delete`;

                                const scopeInput = document.createElement("input");
                                scopeInput.type = "hidden";
                                scopeInput.name = "delete_scope";
                                scopeInput.value = "following";

                                form.appendChild(scopeInput);
                                document.body.appendChild(form);
                                form.submit();
                            }
                        });

                        reminderButtons.appendChild(deleteFutureButton);
                    }

                    titleRow.appendChild(reminderButtons);

                } else if (event.status === "completed") {
                    const completedLabel = document.createElement("span");
                    completedLabel.className = "badge bg-success flex-shrink-0";
                    completedLabel.innerHTML =
                        '<i class="bi bi-check-circle-fill me-1"></i> Completed';

                    titleRow.appendChild(completedLabel);
                }
            }

            const petName = document.createElement("p");
            petName.textContent = `Pet: ${event.pet_name}`;

            const eventType = document.createElement("p");
            eventType.textContent =
                event.event_category === "activity"
                    ? "Care Activity"
                    : event.event_category === "observation"
                        ? "Wellness Observation"
                        : "Reminder";

            eventCard.appendChild(titleRow);
            eventCard.appendChild(petName);
            eventCard.appendChild(eventType);

            if (
                event.event_category !== "reminder" &&
                event.event_type
            ) {
                const category = document.createElement("p");
                category.textContent = `Category: ${event.event_type}`;
                eventCard.appendChild(category);
            }

            if (
                event.event_category !== "reminder" &&
                event.subcategory
            ) {
                const subcategory = document.createElement("p");
                subcategory.textContent = `Subcategory: ${event.subcategory}`;
                eventCard.appendChild(subcategory);
            }

            if (event.event_category === "reminder") {
                const reminderDetails = document.createElement("p");
                reminderDetails.textContent =
                    `Time: ${event.event_time} — Status: ${event.status.replace("_", " ")}`;
                eventCard.appendChild(reminderDetails);
            }

            if (event.description) {
                const description = document.createElement("p");
                description.textContent = event.description;
                eventCard.appendChild(description);
            }

            selectedDateEvents.appendChild(eventCard);
        });
    }

    previousMonthButton.addEventListener("click", function () {
        displayedMonth--;

        if (displayedMonth < 0) {
            displayedMonth = 11;
            displayedYear--;
        }

        renderCalendar();
    });

    nextMonthButton.addEventListener("click", function () {
        displayedMonth++;

        if (displayedMonth > 11) {
            displayedMonth = 0;
            displayedYear++;
        }

        renderCalendar();
    });

    petFilter.addEventListener("change", function () {
        renderCalendar();
        renderSelectedDateEvents();
    });

    eventFilters.forEach(filter => {
        filter.addEventListener("change", function () {
            renderCalendar();
            renderSelectedDateEvents();
        });
    });

    renderPetLegend();
    renderCalendar();
    renderSelectedDateEvents();
});
