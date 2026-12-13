document.addEventListener("DOMContentLoaded", function () {
    const petSelect = document.getElementById("pet_id");
    const categorySelect = document.getElementById("activity_type");

    const categoryData = document.getElementById("pet-categories");

    if (!petSelect || !categorySelect || !categoryData) {
        return;
    }

    const petCategories = JSON.parse(categoryData.textContent);

    function updateCategories() {
        const selectedPet = petSelect.value;
        const categories = petCategories[selectedPet] || [];

        categorySelect.innerHTML = "";

        if (!selectedPet) {
            categorySelect.add(new Option("Select a pet first", ""));
            categorySelect.disabled = true;
            return;
        }

        if (categories.length === 0) {
            categorySelect.add(new Option("No tracking categories available", ""));
            categorySelect.disabled = true;
            return;
        }

        categorySelect.add(new Option("Select a category", ""));

        categories.forEach(category => {
            categorySelect.add(new Option(category, category));
        });

        categorySelect.disabled = false;
    }

    petSelect.addEventListener("change", updateCategories);

    updateCategories();
});
