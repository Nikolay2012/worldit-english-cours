const theoryPanelTitle = document.getElementById("theoryPanelTitle");
const theoryEditForm = document.getElementById("theoryEditForm");
const theoryEditBlockTemplate = document.getElementById("theoryEditBlockTemplate");
const editTheoryButton = document.getElementById("editTheoryButton");
const saveTheoryButton = document.getElementById("saveTheoryButton");
const theoryDeleteBlockModal = document.getElementById("theoryDeleteBlockModal"); // ИЗМЕНЕНО
const confirmTheoryDeleteBlockButton = document.getElementById("confirmTheoryDeleteBlockButton"); // ИЗМЕНЕНО
const cancelTheoryDeleteBlockButton = document.getElementById("cancelTheoryDeleteBlockButton"); // ИЗМЕНЕНО
const closeTheoryDeleteBlockModalButton = document.getElementById("closeTheoryDeleteBlockModalButton"); // ИЗМЕНЕНО
const theoryExitEditModal = document.getElementById("theoryExitEditModal"); // ДОБАВЛЕНО
const confirmTheoryExitEditButton = document.getElementById("confirmTheoryExitEditButton"); // ДОБАВЛЕНО
const cancelTheoryExitEditButton = document.getElementById("cancelTheoryExitEditButton"); // ДОБАВЛЕНО
const closeTheoryExitEditModalButton = document.getElementById("closeTheoryExitEditModalButton"); // ДОБАВЛЕНО
const theoryEditModalCover = document.getElementById("modalCover"); // ДОБАВЛЕНО

const THEORY_PANEL_TITLE = "Допомога";
const THEORY_EDIT_TITLE = "Редагування теорії";

const theoryEditFormSnapshot = theoryEditForm.innerHTML;
const theoryEditBlocks = new Map();

let isTheoryEditing = false;
let isTheoryConfirmOpened = false; // ИЗМЕНЕНО
let theoryBlockToDelete = null; // ИЗМЕНЕНО

function getTheoryTotalFormsInput() {
    return theoryEditForm.querySelector('input[name="theory-TOTAL_FORMS"]');
}

function isTheoryEditLocked() {
    return isTheoryEditing && !isTheoryCreateModalOpened;
}

function initTheoryEditBlock(block) {
    setTheoryEditorText(
        block.querySelector(".theory-edit-editor"),
        block.querySelector(".theory-edit-text-input").value
    );

    theoryEditBlocks.set(block, createTheoryImagesState());
}

function initTheoryEditBlocks() {
    theoryEditForm.querySelectorAll(".theory-edit-block").forEach(initTheoryEditBlock);
}

function clearTheoryEditBlocks() {
    theoryEditBlocks.forEach(revokeTheoryImages);
    theoryEditBlocks.clear();
}

function addTheoryEditBlock({ title, text, images }) {
    const totalFormsInput = getTheoryTotalFormsInput();
    const index = Number(totalFormsInput.value);
    const wrapper = document.createElement("div");

    wrapper.innerHTML = theoryEditBlockTemplate.innerHTML.replaceAll("__prefix__", index);

    const block = wrapper.firstElementChild;

    block.querySelector(".theory-edit-title").value = title;
    block.querySelector(".theory-edit-text-input").value = text;

    theoryEditForm.querySelector("#openTheoryCreateModalButton").before(block);
    totalFormsInput.value = index + 1;

    initTheoryEditBlock(block);

    const state = theoryEditBlocks.get(block);
    const dropArea = block.querySelector(".theory-edit-drop-area");

    images.forEach((image) => {
        state.images.push(image);
        renderTheoryImage(dropArea, image);
    });

    return block;
}

function deleteTheoryEditBlock(block) {
    block.querySelector('input[name$="-DELETE"]').checked = true;
    block.classList.add("is-deleted");
}

function openTheoryConfirmModal(modal) { // ИЗМЕНЕНО
    isTheoryConfirmOpened = true;
    openModal(modal);
}

function closeTheoryConfirmModal() { // ИЗМЕНЕНО
    closeModal();
    isTheoryConfirmOpened = false;
    theoryBlockToDelete = null;
}

function requestTheoryBlockDelete(block) { // ДОБАВЛЕНО
    theoryBlockToDelete = block;
    openTheoryConfirmModal(theoryDeleteBlockModal);
}

function requestTheoryEditExit() { // ИЗМЕНЕНО
    openTheoryConfirmModal(theoryExitEditModal);
}

function enterTheoryEditMode() {
    initTheoryEditBlocks();
    isTheoryEditing = true;
    theoryPanel.classList.add("is-editing");
    theoryPanelTitle.textContent = THEORY_EDIT_TITLE;
}

function exitTheoryEditMode() { // ИЗМЕНЕНО
    clearTheoryEditBlocks();
    theoryEditForm.innerHTML = theoryEditFormSnapshot;
    isTheoryEditing = false;
    theoryPanel.classList.remove("is-editing");
    theoryPanelTitle.textContent = THEORY_PANEL_TITLE;
}

function prepareTheoryEditBlock(block, number) {
    const title = block.querySelector(".theory-edit-title").value.trim();
    const text = getTheoryEditorText(block.querySelector(".theory-edit-editor")).trim();

    if (!title) {
        showMessage(`Блок ${number}: вкажіть назву блоку теорії`);
        return false;
    }

    if (!text) {
        showMessage(`Блок ${number}: вкажіть текст блоку теорії`);
        return false;
    }

    const state = theoryEditBlocks.get(block);

    block.querySelector(".theory-edit-text-input").value = text;
    block.querySelector(".theory-edit-deleted-images").value = [...state.deletedImageIds].join(",");
    setTheoryImagesInputFiles(block.querySelector(".file-input"), state);

    return true;
}

function prepareTheoryEditForm() {
    const activeBlocks = theoryEditForm.querySelectorAll(".theory-edit-block:not(.is-deleted)");

    return Array.from(activeBlocks).every((block, index) => prepareTheoryEditBlock(block, index + 1));
}

function openTheoryPanelAfterReload() {
    if (sessionStorage.getItem("openTheoryPanel") !== "1") {
        return;
    }

    sessionStorage.removeItem("openTheoryPanel");
    document.getElementById("openTheoryPanelButton").click();
}

editTheoryButton.addEventListener("click", enterTheoryEditMode);

saveTheoryButton.addEventListener("click", () => {
    if (!prepareTheoryEditForm()) {
        return;
    }

    const formData = new FormData(theoryEditForm);

    for (const [key, value] of formData.entries()) {
        console.log(key, value);
    }
});

theoryEditForm.addEventListener("submit", (event) => {
    event.preventDefault();
});

theoryEditForm.addEventListener("click", (event) => {
    const block = event.target.closest(".theory-edit-block");

    if (!block) {
        return;
    }

    if (event.target.closest(".theory-edit-block-delete")) {
        requestTheoryBlockDelete(block); // ИЗМЕНЕНО
        return;
    }

    const removeButton = event.target.closest(".remove-file");

    if (removeButton) {
        removeTheoryImage(theoryEditBlocks.get(block), removeButton.closest(".file-container"));
        return;
    }

    const dropArea = event.target.closest(".theory-edit-drop-area");

    if (!dropArea || event.target.matches(".file-input, .additional-file-input")) {
        return;
    }

    dropArea.querySelector(".additional-file-input").click();
});

theoryEditForm.addEventListener("change", (event) => {
    if (!event.target.matches(".file-input, .additional-file-input")) {
        return;
    }

    const block = event.target.closest(".theory-edit-block");

    addTheoryImages(
        theoryEditBlocks.get(block),
        block.querySelector(".theory-edit-drop-area"),
        event.target.files
    );

    event.target.value = "";
});

theoryEditForm.addEventListener("input", (event) => {
    const editor = event.target.closest(".theory-edit-editor");

    if (editor) {
        clearEmptyTheoryEditor(editor);
    }
});

theoryEditForm.addEventListener("keydown", (event) => {
    if (event.target.closest(".theory-edit-editor")) {
        handleTheoryEditorKeydown(event);
    }
});

theoryEditForm.addEventListener("paste", (event) => {
    if (event.target.closest(".theory-edit-editor")) {
        handleTheoryEditorPaste(event);
    }
});

["dragenter", "dragover"].forEach((eventName) => {
    theoryEditForm.addEventListener(eventName, (event) => {
        const dropArea = event.target.closest(".theory-edit-drop-area");

        if (!dropArea) {
            return;
        }

        event.preventDefault();
        dropArea.classList.add("is-dragover");
    });
});

theoryEditForm.addEventListener("dragleave", (event) => {
    const dropArea = event.target.closest(".theory-edit-drop-area");

    if (dropArea && !dropArea.contains(event.relatedTarget)) {
        dropArea.classList.remove("is-dragover");
    }
});

theoryEditForm.addEventListener("drop", (event) => {
    if (event.target.closest(".theory-edit-editor")) {
        event.preventDefault();
        return;
    }

    const dropArea = event.target.closest(".theory-edit-drop-area");

    if (!dropArea) {
        return;
    }

    event.preventDefault();
    dropArea.classList.remove("is-dragover");

    addTheoryImages(
        theoryEditBlocks.get(dropArea.closest(".theory-edit-block")),
        dropArea,
        event.dataTransfer.files
    );
});

confirmTheoryDeleteBlockButton.addEventListener("click", () => { // ИЗМЕНЕНО
    const block = theoryBlockToDelete;

    closeTheoryConfirmModal();

    if (block) {
        deleteTheoryEditBlock(block);
    }
});

confirmTheoryExitEditButton.addEventListener("click", () => { // ДОБАВЛЕНО
    closeTheoryConfirmModal();
    exitTheoryEditMode();
    closeTheoryPanelButton.click();
});

[ // ДОБАВЛЕНО
    cancelTheoryDeleteBlockButton,
    closeTheoryDeleteBlockModalButton,
    cancelTheoryExitEditButton,
    closeTheoryExitEditModalButton,
].forEach((button) => {
    button.addEventListener("click", closeTheoryConfirmModal);
});

theoryEditModalCover.addEventListener("mousedown", (event) => { // ДОБАВЛЕНО
    if (event.target === theoryEditModalCover && isTheoryConfirmOpened) {
        closeTheoryConfirmModal();
    }
});

document.addEventListener("mousedown", (event) => {
    if (isTheoryEditLocked() && event.target.closest("#theoryPanelCover")) {
        event.stopPropagation();
    }
}, true);

document.addEventListener("click", (event) => {
    if (!isTheoryEditLocked() || !event.target.closest("#closeTheoryPanelButton, #theoryPanelCover")) {
        return;
    }

    event.preventDefault();
    event.stopPropagation();
    requestTheoryEditExit();
}, true);

document.addEventListener("keydown", (event) => { // ИЗМЕНЕНО
    if (!isTheoryEditLocked() || event.key !== "Escape") {
        return;
    }

    event.preventDefault();
    event.stopPropagation();

    if (isTheoryConfirmOpened) {
        closeTheoryConfirmModal();
        return;
    }

    requestTheoryEditExit();
}, true);

openTheoryPanelAfterReload();