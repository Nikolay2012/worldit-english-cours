const theoryPanelTitle = document.getElementById("theoryPanelTitle");
const theoryEditForm = document.getElementById("theoryEditForm");
const theoryEditBlockTemplate = document.getElementById("theoryEditBlockTemplate");
const editTheoryButton = document.getElementById("editTheoryButton");
const saveTheoryButton = document.getElementById("saveTheoryButton");
const theoryDeleteBlockModal = document.getElementById("theoryDeleteBlockModal");
const confirmTheoryDeleteBlockButton = document.getElementById("confirmTheoryDeleteBlockButton");
const cancelTheoryDeleteBlockButton = document.getElementById("cancelTheoryDeleteBlockButton");
const closeTheoryDeleteBlockModalButton = document.getElementById("closeTheoryDeleteBlockModalButton");
const theoryExitEditModal = document.getElementById("theoryExitEditModal");
const confirmTheoryExitEditButton = document.getElementById("confirmTheoryExitEditButton");
const cancelTheoryExitEditButton = document.getElementById("cancelTheoryExitEditButton");
const closeTheoryExitEditModalButton = document.getElementById("closeTheoryExitEditModalButton");
const theoryEditModalCover = document.getElementById("modalCover");

const THEORY_PANEL_TITLE = "Допомога";
const THEORY_EDIT_TITLE = "Редагування теорії";

const theoryEditFormSnapshot = theoryEditForm.innerHTML;
const theoryEditBlocks = new Map();

let isTheoryEditing = false;
let isTheoryConfirmOpened = false;
let theoryBlockToDelete = null;
let draggedTheoryBlock = null;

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
    updateTheoryTasksField(block.querySelector(".theory-edit-tasks-field"));
}

function initTheoryEditBlocks() {
    theoryEditForm.querySelectorAll(".theory-edit-block").forEach(initTheoryEditBlock);
}

function clearTheoryEditBlocks() {
    theoryEditBlocks.forEach(revokeTheoryImages);
    theoryEditBlocks.clear();
}

function getAttachedTheoryIds() {
    const inputs = theoryEditForm.querySelectorAll(
        ".theory-edit-block:not(.is-deleted) .theory-edit-attached-id"
    );

    return Array.from(inputs, (input) => Number(input.value)).filter(Boolean);
}

function selectTheoryTasks(block, taskIds) {
    Array.from(block.querySelector(".theory-edit-tasks").options).forEach((option) => {
        if (taskIds.includes(Number(option.value))) {
            option.selected = true;
        }
    });
}

function addTheoryEditBlock({title, text, images= [], attachedId="", savedImages=[], taskIds=[]}) { 

    const totalFormsInput = getTheoryTotalFormsInput();
    const index = Number(totalFormsInput.value);
    const wrapper = document.createElement("div");

    wrapper.innerHTML = theoryEditBlockTemplate.innerHTML.replaceAll(
        "__prefix__", 
        index
    );

    const block = wrapper.firstElementChild;

    block.querySelector(".theory-edit-title").value = title;
    block.querySelector(".theory-edit-text-input").value = text;
    block.querySelector(".theory-edit-attached-id").value = attachedId;
    selectTheoryTasks(block, taskIds);

    theoryEditForm.append(block);
    totalFormsInput.value = index + 1;

    initTheoryEditBlock(block);

    const state = theoryEditBlocks.get(block);
    const dropArea = block.querySelector(".theory-edit-drop-area");

    savedImages.forEach((image) => renderSavedTheoryImage(dropArea, image));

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

function openTheoryConfirmModal(modal) {
    isTheoryConfirmOpened = true;
    openModal(modal);
}

function closeTheoryConfirmModal() {
    closeModal();
    isTheoryConfirmOpened = false;
    theoryBlockToDelete = null;
}

function requestTheoryBlockDelete(block) {
    theoryBlockToDelete = block;
    openTheoryConfirmModal(theoryDeleteBlockModal);
}

function requestTheoryEditExit() {
    openTheoryConfirmModal(theoryExitEditModal);
}

function enterTheoryEditMode() {
    initTheoryEditBlocks();
    isTheoryEditing = true;
    theoryPanel.classList.add("is-editing");
    theoryPanelTitle.textContent = THEORY_EDIT_TITLE;
}

function exitTheoryEditMode() {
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
    const activeBlocks = Array.from(theoryEditForm.querySelectorAll(
        ".theory-edit-block:not(.is-deleted)"
    ));

    setTheoryEditBlocksOrder(activeBlocks);

    return activeBlocks.every(
        (block, index) => prepareTheoryEditBlock(block, index + 1)
    );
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

    // temp
    if (getAttachedTheoryIds().length) { // ДОБАВЛЕНО (временно, до этапа 2)
        for (const [key, value] of new FormData(theoryEditForm).entries()) {
            console.log(key, value);
        }

        return;
    }

    saveTheoryButton.disabled = true;
    sessionStorage.setItem("openTheoryPanel", "1");
    theoryEditForm.submit();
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
        requestTheoryBlockDelete(block);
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
    
    if (event.target.matches(".theory-edit-tasks-menu")) {
        toggleTheoryTask(event.target);
        return;
    }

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

theoryEditForm.addEventListener("dragstart", (event) => {
    
    if (event.target instanceof Element && event.target.matches(".theory-edit-block-handle")) {
        startTheoryBlockDrag(event);
    }
});

["dragenter", "dragover"].forEach((eventName) => {
    theoryEditForm.addEventListener(eventName, (event) => {
        if (draggedTheoryBlock) {
            moveTheoryBlockDrag(event);
            return;
        }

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
    
    if (draggedTheoryBlock || event.target.closest(".theory-edit-editor")) {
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

theoryEditForm.addEventListener("dragend", finishTheoryBlockDrag);

confirmTheoryDeleteBlockButton.addEventListener("click", () => {
    const block = theoryBlockToDelete;

    closeTheoryConfirmModal();

    if (block) {
        deleteTheoryEditBlock(block);
    }
});

confirmTheoryExitEditButton.addEventListener("click", () => {
    closeTheoryConfirmModal();
    exitTheoryEditMode();
    closeTheoryPanelButton.click();
});

[
    cancelTheoryDeleteBlockButton,
    closeTheoryDeleteBlockModalButton,
    cancelTheoryExitEditButton,
    closeTheoryExitEditModalButton,
].forEach((button) => {
    button.addEventListener("click", closeTheoryConfirmModal);
});

theoryEditModalCover.addEventListener("mousedown", (event) => {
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

document.addEventListener("keydown", (event) => {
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

function setTheoryEditBlocksOrder(blocks) {
    blocks.forEach((block, index) => {
        block.querySelector(".theory-edit-order").value = index;
    });
}

function startTheoryBlockDrag(event) {
    const block = event.target.closest(".theory-edit-block");
    const rect = block.getBoundingClientRect();

    draggedTheoryBlock = block;

    event.dataTransfer.effectAllowed = "move";
    event.dataTransfer.setData("text/plain", "");
    event.dataTransfer.setDragImage(block, event.clientX - rect.left, event.clientY - rect.top);

    setTimeout(() => {
        if (draggedTheoryBlock === block) {
            block.classList.add("is-dragging");
        }
    });
}

function moveTheoryBlockDrag(event) {
    event.preventDefault();
    event.dataTransfer.dropEffect = "move";

    const block = event.target.closest(".theory-edit-block");

    if (!block || block === draggedTheoryBlock) {
        return;
    }

    const rect = block.getBoundingClientRect();
    const isAfter = event.clientY > rect.top + rect.height / 2;
    const sibling = isAfter ? block.nextElementSibling : block.previousElementSibling;

    if (sibling === draggedTheoryBlock) {
        return;
    }

    if (isAfter) {
        block.after(draggedTheoryBlock);
    } else {
        block.before(draggedTheoryBlock);
    }
}

function finishTheoryBlockDrag() {

    if (!draggedTheoryBlock) {
        return;
    }

    draggedTheoryBlock.classList.remove("is-dragging");
    draggedTheoryBlock = null;
}

function updateTheoryTasksField(field) {

    const menu = field.querySelector(".theory-edit-tasks-menu");
    const options = Array.from(field.querySelector(".theory-edit-tasks").options);

    const placeholder = new Option("Оберіть завдання:", "", false, false);
    placeholder.disabled = true;

    const menuOptions = options.map((option) => {
        const menuOption = new Option(`${option.selected ? "✓ " : ""}${option.text}`, option.value);
        menuOption.disabled = option.value === field.dataset.currentTaskId;

        return menuOption;
    });

    const names = options.filter((option) => option.selected).map((option) => {
        const name = document.createElement("span");
        name.textContent = option.text;

        return name;
    });

    menu.replaceChildren(placeholder, ...menuOptions);
    menu.selectedIndex = -1;
    field.querySelector(".theory-edit-tasks-summary").replaceChildren(...names);
}

function toggleTheoryTask(menu) {
    const field = menu.closest(".theory-edit-tasks-field");
    const option = field.querySelector(`.theory-edit-tasks option[value="${menu.value}"]`);

    option.selected = !option.selected;
    updateTheoryTasksField(field);
}