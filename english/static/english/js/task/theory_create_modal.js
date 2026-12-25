const theoryCreateModal = document.getElementById("theoryCreateModal");
const theoryCreateForm = document.getElementById("theoryCreateForm");
const theoryCreateEditor = document.getElementById("theoryCreateEditor");
const theoryCreateTitleInput = document.getElementById("theoryCreateTitleInput");
const theoryCreateDropArea = theoryCreateModal.querySelector(".drop-area");
const theoryCreateAdditionalInput = theoryCreateModal.querySelector(".additional-file-input");
const cancelTheoryCreateButton = document.getElementById("cancelTheoryCreateButton");
const closeTheoryCreateModalButton = document.getElementById("closeTheoryCreateModalButton");
const theoryModalCover = document.getElementById("modalCover");
const theoryCreateNewTab = document.getElementById("theoryCreateNewTab");
const theoryCreateExistingTab = document.getElementById("theoryCreateExistingTab");

let isTheoryCreateModalOpened = false;
let isTheoryExistingMode = false;
let theoryCreateImagesState = createTheoryImagesState();

function clearTheoryCreatePreviews() {
    theoryCreateDropArea.querySelector(".file-img-container").innerHTML = "";
}

function setTheoryCreateMode(isExisting) {
    isTheoryExistingMode = isExisting;

    theoryCreateModal.classList.toggle("is-existing", isExisting);
    theoryCreateNewTab.classList.toggle("is-active", !isExisting);
    theoryCreateNewTab.setAttribute("aria-selected", String(!isExisting));
    theoryCreateExistingTab.classList.toggle("is-active", isExisting);
    theoryCreateExistingTab.setAttribute("aria-selected", String(isExisting));
}

function resetTheoryCreateModal() {
    theoryCreateForm.reset();
    theoryCreateEditor.innerHTML = "";
    theoryCreateDropArea.classList.remove("is-dragover");
    revokeTheoryImages(theoryCreateImagesState);
    clearTheoryCreatePreviews();
    resetTheoryExistingBlocks();
    setTheoryCreateMode(false);
}

function openTheoryCreateModal() {
    resetTheoryCreateModal();
    isTheoryCreateModalOpened = true;
    document.getElementById("closeTheoryPanelButton").click();
    openModal(theoryCreateModal);
}

function closeTheoryCreateModal() {
    closeModal();
    isTheoryCreateModalOpened = false;
    document.getElementById("openTheoryPanelButton").click();
}

function validateTheoryCreateData(title, text) {
    if (!title) {
        showMessage("Вкажіть назву блоку теорії");
        return false;
    }

    if (!text) {
        showMessage("Вкажіть текст блоку теорії");
        return false;
    }

    return true;
}

function createTheoryBlock() {
    const title = theoryCreateTitleInput.value.trim();
    const text = getTheoryEditorText(theoryCreateEditor).trim();

    if (!validateTheoryCreateData(title, text)) {
        return null;
    }

    const block = addTheoryEditBlock({
        title,
        text,
        images: theoryCreateImagesState.images,
    });

    theoryCreateImagesState = createTheoryImagesState();
    clearTheoryCreatePreviews();

    return block;
}

function attachTheoryBlocks() {
    const selectedBlocks = getSelectedTheoryBlocks();

    if (!selectedBlocks.length) {
        showMessage("Оберіть хоча б один блок теорії");
        return null;
    }

    const blocks = selectedBlocks.map((block) => addTheoryEditBlock({
        title: block.title,
        text: block.text,
        attachedId: block.id,
        savedImages: block.images,
        taskIds: block.task_ids,
    }));

    return blocks.at(-1);
}

document.addEventListener("click", (event) => {
    if (event.target.closest("#openTheoryCreateModalButton")) {
        openTheoryCreateModal();
    }
});

theoryCreateEditor.addEventListener("input", () => {
    clearEmptyTheoryEditor(theoryCreateEditor);
});

theoryCreateEditor.addEventListener("keydown", handleTheoryEditorKeydown);
theoryCreateEditor.addEventListener("paste", handleTheoryEditorPaste);

theoryCreateEditor.addEventListener("drop", (event) => {
    event.preventDefault();
});

theoryCreateDropArea.addEventListener("change", (event) => {
    if (!event.target.matches(".file-input, .additional-file-input")) {
        return;
    }

    addTheoryImages(theoryCreateImagesState, theoryCreateDropArea, event.target.files);
    event.target.value = "";
});

theoryCreateDropArea.addEventListener("click", (event) => {
    const removeButton = event.target.closest(".remove-file");

    if (removeButton) {
        removeTheoryImage(theoryCreateImagesState, removeButton.closest(".file-container"));
        return;
    }

    if (event.target.matches(".file-input, .additional-file-input")) {
        return;
    }

    theoryCreateAdditionalInput.click();
});

["dragenter", "dragover"].forEach((eventName) => {
    theoryCreateDropArea.addEventListener(eventName, (event) => {
        event.preventDefault();
        theoryCreateDropArea.classList.add("is-dragover");
    });
});

theoryCreateDropArea.addEventListener("dragleave", (event) => {
    if (!theoryCreateDropArea.contains(event.relatedTarget)) {
        theoryCreateDropArea.classList.remove("is-dragover");
    }
});

theoryCreateDropArea.addEventListener("drop", (event) => {
    event.preventDefault();
    theoryCreateDropArea.classList.remove("is-dragover");
    addTheoryImages(theoryCreateImagesState, theoryCreateDropArea, event.dataTransfer.files);
});

cancelTheoryCreateButton.addEventListener("click", closeTheoryCreateModal);
closeTheoryCreateModalButton.addEventListener("click", closeTheoryCreateModal);

theoryModalCover.addEventListener("mousedown", (event) => {
    if (event.target !== theoryModalCover || !isTheoryCreateModalOpened) {
        return;
    }

    closeTheoryCreateModal();
});

theoryCreateNewTab.addEventListener("click", () => setTheoryCreateMode(false));
theoryCreateExistingTab.addEventListener("click", () => setTheoryCreateMode(true));

theoryCreateForm.addEventListener("submit", (event) => {
    event.preventDefault();

    const block = isTheoryExistingMode ? attachTheoryBlocks() : createTheoryBlock();

    if (!block) {
        return;
    }

    closeTheoryCreateModal();
    block.scrollIntoView({
        behavior: "smooth", 
        block: "end"
    });
});