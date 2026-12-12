const photoInput = document.getElementById("photo");
const previewSection = document.getElementById("photo-preview-section");
const previewFrame = document.getElementById("photo-preview-frame");
const previewImage = document.getElementById("photo-preview-image");
const photoPositionInput = document.getElementById("photo_position");

if (
    photoInput &&
    previewSection &&
    previewFrame &&
    previewImage &&
    photoPositionInput
) {
    const savedPosition = photoPositionInput.value.match(
        /(\d+(?:\.\d+)?)%\s+(\d+(?:\.\d+)?)%/
    );

    let positionX = savedPosition ? Number(savedPosition[1]) : 50;
    let positionY = savedPosition ? Number(savedPosition[2]) : 50;

    let startX = 0;
    let startY = 0;
    let pointerStartX = 0;
    let pointerStartY = 0;
    let overflowX = 0;
    let overflowY = 0;
    let activePointer = null;
    let currentPhotoUrl = null;

    function updatePhotoPosition() {
        previewImage.style.objectPosition =
            `${positionX}% ${positionY}%`;

        photoPositionInput.value =
            `${positionX}% ${positionY}%`;
    }

    function calculateOverflow() {
        const frameWidth = previewFrame.clientWidth;
        const frameHeight = previewFrame.clientHeight;

        const imageWidth = previewImage.naturalWidth;
        const imageHeight = previewImage.naturalHeight;

        if (!imageWidth || !imageHeight) {
            return;
        }

        const scale = Math.max(
            frameWidth / imageWidth,
            frameHeight / imageHeight
        );

        overflowX = Math.max(0, imageWidth * scale - frameWidth);
        overflowY = Math.max(0, imageHeight * scale - frameHeight);
    }

    updatePhotoPosition();

    if (previewImage.complete && previewImage.naturalWidth) {
        calculateOverflow();
    }

    previewImage.addEventListener("load", calculateOverflow);

    photoInput.addEventListener("change", function () {
        const photo = this.files[0];

        if (!photo) {
            return;
        }

        if (currentPhotoUrl) {
            URL.revokeObjectURL(currentPhotoUrl);
        }

        currentPhotoUrl = URL.createObjectURL(photo);

        positionX = 50;
        positionY = 50;
        updatePhotoPosition();

        previewImage.src = currentPhotoUrl;
        previewSection.hidden = false;
    });

    previewFrame.addEventListener("pointerdown", function (event) {
        if (!previewImage.complete || !previewImage.naturalWidth) {
            return;
        }

        calculateOverflow();

        if (overflowX === 0 && overflowY === 0) {
            return;
        }

        activePointer = event.pointerId;
        pointerStartX = event.clientX;
        pointerStartY = event.clientY;
        startX = positionX;
        startY = positionY;

        previewFrame.setPointerCapture(event.pointerId);
    });

    previewFrame.addEventListener("pointermove", function (event) {
        if (activePointer !== event.pointerId) {
            return;
        }

        const changeX = event.clientX - pointerStartX;
        const changeY = event.clientY - pointerStartY;

        if (overflowX > 0) {
            positionX = Math.max(
                0,
                Math.min(100, startX - changeX * 100 / overflowX)
            );
        }

        if (overflowY > 0) {
            positionY = Math.max(
                0,
                Math.min(100, startY - changeY * 100 / overflowY)
            );
        }

        updatePhotoPosition();
    });

    function stopDragging(event) {
        if (activePointer === event.pointerId) {
            activePointer = null;
        }
    }

    previewFrame.addEventListener("pointerup", stopDragging);
    previewFrame.addEventListener("pointercancel", stopDragging);
}