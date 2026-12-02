
function isValidCsvFile(file) {

    if (!file.name.toLowerCase().endsWith(".csv")) {
        showMessage("Файл має бути у форматі .csv");
        return false;
    }

    if (file.size === 0) {
        showMessage("Неможливо завантажити порожній файл");
        return false;
    }

    if (file.size > MAX_CSV_SIZE) {
        showMessage("Файл не може перевищувати 1 МБ");
        return false;
    }

    return true;
}

function setSelectedFile(file) {
    setDropzoneFile(uploadCsvDropzone, uploadCsvFileName, file);
}

function setSelectedVariantsFile(file) {
    setDropzoneFile(uploadCsvVariantsDropzone, uploadCsvVariantsFileName, file);
}

function setDropzoneFile(dropzone, fileNameElement, file) {
    dropzone.classList.toggle("has-file", Boolean(file));
    fileNameElement.textContent = file ? `Файл: ${file.name}` : DEFAULT_FILE_HINT;
    confirmUploadCsvButton.disabled = !isUploadReady();
}

function handleCsvInputChange(input, setFile) {
    const file = input.files[0];

    if (!file || !isValidCsvFile(file)) {
        input.value = "";
        setFile(null);
        return;
    }

    setFile(file);
}

function isUploadReady() {

    if (!uploadCsvInput.files[0]) {
        return false;
    }

    if (uploadCsvVariantsInput && !uploadCsvVariantsInput.files[0]) {
        return false;
    }

    return true;
}

function setUploadCsvLoading(isLoading) {
    uploadCsvModal.classList.toggle("is-loading", isLoading);
    confirmUploadCsvButton.disabled = isLoading || !isUploadReady();
}

function setUploadCsvList(isList) {
    uploadCsvModal.classList.toggle("is-list", isList);
    uploadCsvModal.classList.remove("is-loading");
    uploadCsvTitle.textContent = isList ? LIST_TITLE : DEFAULT_TITLE;
}

function setUploadCsvConfirmDelete(isConfirm) {
    uploadCsvModal.classList.toggle("is-confirm-delete", isConfirm);
    uploadCsvTitle.textContent = isConfirm ? DELETE_LIST_TITLE : LIST_TITLE;
}

function resetUploadCsvModal() {

    uploadCsvInput.value = "";
    setSelectedFile(null);

    if (uploadCsvVariantsInput) {
        uploadCsvVariantsInput.value = "";
        setSelectedVariantsFile(null);
    }

    setUploadCsvLoading(false);
    setUploadCsvList(false);

    uploadCsvModal.classList.remove(
        "is-confirm-delete", "is-create-word", 
        "is-edit-word", "is-sentence-form", 
        "is-sentence-gaps", "is-fill-sentences",
        "is-confirm-delete-sentence", "is-confirm-delete-word"
    );
    confirmDeleteListButton.disabled = false;

    resetWordForm();

    isOpenedFromWordsPanel = false;
    isOpenedFromSentencesPanel = false;
}

function createCategory(category) {
    const section = wordsCategoryTemplate.content.firstElementChild.cloneNode(true);

    // Аналог capitalize
    section.querySelector(".words-category-title").textContent =
        category.category.charAt(0).toUpperCase() + category.category.slice(1);
    section.querySelector(".add-words-button").dataset.category = category.category;

    const list = section.querySelector(".words-list");
    for (const word of category.words) {
        list.append(createWordRow(word));
    }

    return section;
}

function createWordRow(word) {
    const item = wordRowTemplate.content.firstElementChild.cloneNode(true);
    const row = item.querySelector(".word-row");

    row.dataset.stepId = word.step_id;
    row.querySelector(".word-text").textContent = word.question.text;
    row.querySelector(".word-translation").textContent = word.translation;

    wordsByStepId.set(word.step_id, word);
    
    return item;
}

function openWordForm(mode, word) {
    resetWordForm();

    wordFormState.mode = mode;

    if (mode === "create") {
        wordFormState.category = word.category;
    } else {
        wordFormState.stepId = word.step_id;
        wordInput.value = word.question.text;
        translationInput.value = word.translation;

        for (const image of word.images) {
            if (!image.is_placeholder) {
                imageStates[image.order].previewUrl = image.url;
            }
        }
    }

    imageSlots.forEach((slot, order) => renderImageSlot(order));

    uploadCsvModal.classList.add(mode === "create" ? "is-create-word" : "is-edit-word");
    uploadCsvTitle.textContent = mode === "create" ? CREATE_WORD_TITLE : EDIT_WORD_TITLE;
}

function closeWordForm() {
    uploadCsvModal.classList.remove("is-create-word", "is-edit-word");
    uploadCsvTitle.textContent = LIST_TITLE;
    resetWordForm();
}

function resetWordForm() {
    for (const state of imageStates) {
        revokePreview(state.previewUrl);
    }

    wordFormState = {
        mode: null,
        stepId: null, 
        category: null
    };

    wordInput.value = "";
    translationInput.value = "";

    imageStates = [];
    imageSlots.forEach((slot, order) => {
        imageStates.push({
            action: "keep", 
            file: null, 
            previewUrl: null
        });
        renderImageSlot(order);
    });
}

function replaceImage(order, file) {
    revokePreview(imageStates[order].previewUrl);

    imageStates[order] = {
        action: "replace",
        file: file,
        previewUrl: URL.createObjectURL(file)
    };

    renderImageSlot(order);
}

function removeImage(order) {
    revokePreview(imageStates[order].previewUrl);

    imageStates[order] = {
        action: "remove",
        file: null,
        previewUrl: null
    };

    renderImageSlot(order);
}

function renderImageSlot(order) {
    const slot = imageSlots[order];
    const state = imageStates[order];

    slot.querySelector(".upload-csv-image-preview").src = state.previewUrl || PLACEHOLDER_IMAGE_URL;
    slot.classList.toggle("has-image", Boolean(state.previewUrl));
}

function revokePreview(url) {

    if (url && url.startsWith("blob:")) {
        URL.revokeObjectURL(url);
    }
}

function isValidImageFile(file) {
    const name = file.name.toLowerCase();

    if (!IMAGE_EXTENSIONS.some((extension) => name.endsWith(extension))) {
        showMessage("Зображення має бути у форматі .png, .jpg або .jpeg");

        return false;
    }

    if (file.size === 0) {
        showMessage("Неможливо завантажити порожній файл");

        return false;
    }

    if (file.size > MAX_IMAGE_SIZE) {
        showMessage("Зображення не може перевищувати 2 МБ");
        return false;
    }

    return true;
}

function isValidWordForm() {

    if (!wordInput.value.trim()) {
        showMessage("Введіть слово");
        return false;
    }

    if (!translationInput.value.trim()) {
        showMessage("Введіть переклад");
        return false;
    }

    return true;
}

function collectWordFormData() {
    const formData = new FormData();

    formData.append("word", wordInput.value.trim());
    formData.append("translation", translationInput.value.trim());

    if (wordFormState.mode === "create") {
        formData.append("category", wordFormState.category);
    }

    imageStates.forEach((state, order) => {
        if (state.action === "replace") {
            formData.append(`image_${order}`, state.file);
        }

        if (state.action === "remove" && wordFormState.mode === "edit") {
            formData.append(`remove_image_${order}`, "1");
        }
    });

    return formData;
}

function reloadIfListLoaded() {
    
    if (isOpenedFromSentencesPanel) {
        isOpenedFromSentencesPanel = false;

        document.dispatchEvent(
            new CustomEvent("sentencesPanelReturn", {
                detail: {
                    change: null
                }
            })
        );
        return;
    }

    if (isOpenedFromWordsPanel) {
        resetUploadCsvModal();

        document.dispatchEvent(
            new CustomEvent("wordsPanelReturn",
                {
                    detail: {
                        change: null
                    }
                }
        ));
        return;
    }

    if (uploadCsvModal.classList.contains("is-list")) {
        window.location.reload();
    }
}

function openUploadCsvFromWordsPanel(mode, word) {
    resetUploadCsvModal();
    isOpenedFromWordsPanel = true;

    setUploadCsvList(true);

    if (mode === "delete") {
        setUploadCsvConfirmDelete(true);
        openModal(uploadCsvModal);
        return;
    }

    openWordForm(mode, word);

    if (word.question) {
        wordInput.value = word.question.text;
        translationInput.value = word.translation;
    }

    if (word.pendingImageStates) {
        word.pendingImageStates.forEach((state, order) => {
            if (state.action === "replace") {
                replaceImage(order, state.file);
            }

            if (state.action === "remove") {
                removeImage(order);
            }
        });
    }

    openModal(uploadCsvModal);
}

function returnToWordsPanel(change=null) {
    resetUploadCsvModal();
    closeModal();
    document.dispatchEvent(new CustomEvent("wordsPanelReturn", {detail: {change}}));
}

function collectWordChange() {
    return {
        mode: wordFormState.mode,
        stepId: wordFormState.stepId,
        category: wordFormState.category,
        word: wordInput.value.trim(),
        translation: translationInput.value.trim(),
        imageStates: imageStates.map((state) => ({
            action: state.action,
            file: state.file
        }))
    };
}

function bindDropzoneDrop(dropzone, input) {
    dropzone.addEventListener("dragover", (event) => {
        event.preventDefault();
    });

    dropzone.addEventListener("drop", (event) => {
        event.preventDefault();

        const file = event.dataTransfer.files[0];

        if (!file) {
            return;
        }

        // data transer для поулчения file list
        const dataTransfer = new DataTransfer();
        dataTransfer.items.add(file);

        input.files = dataTransfer.files;
        input.dispatchEvent(new Event("change"));
    });
}

function openWordDeleteConfirm() {
    uploadCsvModal.classList.remove("is-edit-word");
    uploadCsvModal.classList.add("is-confirm-delete-word");
    uploadCsvTitle.textContent = DELETE_WORD_TITLE;
}

function closeWordDeleteConfirm() {
    uploadCsvModal.classList.remove("is-confirm-delete-word");
    uploadCsvModal.classList.add("is-edit-word");
    uploadCsvTitle.textContent = EDIT_WORD_TITLE;
}