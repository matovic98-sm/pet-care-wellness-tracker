document.addEventListener("DOMContentLoaded", () => {
    const addPetLink = document.getElementById("add-pet-quick-link");
    const addPetSection = document.getElementById("add-pet-section");
    const addPetForm = document.getElementById("add-pet-form");

    if (!addPetLink || !addPetSection || !addPetForm) {
        return;
    }

    addPetLink.addEventListener("click", (event) => {
        event.preventDefault();

        const collapse = bootstrap.Collapse.getOrCreateInstance(
            addPetForm,
            { toggle: false }
        );

        if (addPetForm.classList.contains("show")) {
            addPetSection.scrollIntoView({
                behavior: "smooth",
                block: "start"
            });
        } else {
            addPetForm.addEventListener("shown.bs.collapse", () => {
                addPetSection.scrollIntoView({
                    behavior: "smooth",
                    block: "start"
                });
            }, { once: true });

            collapse.show();
        }
    });
});
