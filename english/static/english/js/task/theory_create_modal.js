const theoryCreateModal = document.getElementById("theoryCreateModal");
const theoryCreateForm = document.getElementById("theoryCreateForm");
const theoryCreateEditor = document.getElementById("theoryCreateEditor");
const theoryCreateTitleInput = document.getElementById("theoryCreateTitleInput"); 
const theoryCreateTextInput = document.getElementById("theoryCreateTextInput"); 
const theoryCreateImagesInput = document.getElementById("theoryCreateImagesInput"); 
const theoryCreateDropArea = theoryCreateModal.querySelector(".drop-area"); 
const theoryCreateImagesContainer = theoryCreateModal.querySelector(".file-img-container"); 
const theoryCreateAdditionalInput = theoryCreateModal.querySelector(".additional-file-input"); 
const theoryCreateAddImageButton = theoryCreateModal.querySelector(".add-file"); 
const cancelTheoryCreateButton = document.getElementById("cancelTheoryCreateButton");
const closeTheoryCreateModalButton = document.getElementById("closeTheoryCreateModalButton");
const theoryModalCover = document.getElementById("modalCover");
const submitTheoryCreateButton = document.getElementById("submitTheoryCreateButton");


const THEORY_IMAGE_EXTENSIONS = ["png", "jpg", "jpeg"]; 
const THEORY_ACCENT_TAGS = ["B", "STRONG"]; 
const THEORY_PARAGRAPH_TAGS = ["DIV", "P"]; 

let isTheoryCreateModalOpened = false;
let theoryImages = [];
let theoryImageId = 0;


document.execCommand("styleWithCSS", false, false); 

function clearEmptyTheoryEditor() {
    if (!theoryCreateEditor.textContent.trim()) {
        theoryCreateEditor.innerHTML = "";
    }
}

function toggleTheoryAccent() { 
    document.execCommand("bold");
}

function wrapTheoryAccentLine(line) { 
    const match = line.match(/^(\s*)([\s\S]*?)(\s*)$/);

    if (!match[2]) {
        return line;
    }

    return `${match[1]}{${match[2]}}${match[3]}`;
}

function wrapTheoryAccent(text) { 
    return text.split("\n").map(wrapTheoryAccentLine).join("\n");
}

function getTheoryEditorText(node, isInsideAccent = false) { 
    let text = "";

    node.childNodes.forEach((child) => {
        if (child.nodeType === Node.TEXT_NODE) {
            text += child.textContent.replace(/\u00a0/g, " ").replace(/[{}]/g, "");
            return;
        }

        if (child.nodeType !== Node.ELEMENT_NODE) {
            return;
        }

        if (child.tagName === "BR") {
            text += "\n";
            return;
        }

        const isAccent = THEORY_ACCENT_TAGS.includes(child.tagName);
        const childText = getTheoryEditorText(child, isInsideAccent || isAccent);

        if (isAccent && !isInsideAccent) {
            text += wrapTheoryAccent(childText);
            return;
        }

        if (THEORY_PARAGRAPH_TAGS.includes(child.tagName) && text && !text.endsWith("\n")) {
            text += "\n";
        }

        text += childText;
    });

    return text;
}

function isTheoryImage(file) { 
    const extension = file.name.split(".").pop().toLowerCase();

    return THEORY_IMAGE_EXTENSIONS.includes(extension) && file.type.startsWith("image/");
}

function isTheoryImageAdded(file) { 
    return theoryImages.some((image) =>
        image.file.name === file.name &&
        image.file.size === file.size &&
        image.file.lastModified === file.lastModified
    );
}

function renderTheoryImage(image) { 
    const container = document.createElement("div");
    container.classList.add("file-container");
    container.dataset.id = image.id;

    const removeButton = document.createElement("img");
    removeButton.classList.add("remove-file");
    removeButton.src = theoryCreateDropArea.dataset.removeIcon;
    removeButton.alt = "trash";

    const preview = document.createElement("img");
    preview.src = image.url;
    preview.alt = image.file.name;

    const name = document.createElement("p");
    name.textContent = image.file.name.slice(0, 10);

    removeButton.addEventListener("click", () => {
        removeTheoryImage(image.id, container);
    });

    container.append(removeButton, preview, name);
    theoryCreateImagesContainer.append(container);
}

function addTheoryImages(files) { 
    const rejectedNames = [];

    Array.from(files).forEach((file) => {
        if (!isTheoryImage(file)) {
            rejectedNames.push(file.name);
            return;
        }

        if (isTheoryImageAdded(file)) {
            return;
        }

        const image = {
            id: theoryImageId++,
            file,
            url: URL.createObjectURL(file),
        };

        theoryImages.push(image);
        renderTheoryImage(image);
    });

    if (rejectedNames.length) {
        showMessage(`Не вдалося додати: ${rejectedNames.join(", ")}. Підтримуються лише зображення .png, .jpg, .jpeg`);
    }
}

function removeTheoryImage(id, container) { 
    const image = theoryImages.find((item) => item.id === id);

    if (image) {
        URL.revokeObjectURL(image.url);
    }

    theoryImages = theoryImages.filter((item) => item.id !== id);
    container.remove();
}

function clearTheoryImages() { 
    theoryImages.forEach((image) => URL.revokeObjectURL(image.url));
    theoryImages = [];
    theoryCreateImagesContainer.innerHTML = "";
}

function resetTheoryCreateModal() { 
    theoryCreateForm.reset();
    theoryCreateEditor.innerHTML = "";
    theoryCreateDropArea.classList.remove("is-dragover");
    clearTheoryImages();
}

function openTheoryCreateModal() {
    resetTheoryCreateModal();
    document.getElementById("closeTheoryPanelButton").click();
    openModal(theoryCreateModal);
    isTheoryCreateModalOpened = true;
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

function buildTheoryCreateFormData(text) { 
    theoryCreateTextInput.value = text;

    const formData = new FormData(theoryCreateForm);

    formData.delete(theoryCreateImagesInput.name);

    theoryImages.forEach((image) => {
        formData.append(theoryCreateImagesInput.name, image.file);
    });

    return formData;
}

document.addEventListener("click", (event) => {
    if (event.target.closest("#openTheoryCreateModalButton")) {
        openTheoryCreateModal();
    }
});

theoryCreateEditor.addEventListener("input", clearEmptyTheoryEditor);

theoryCreateEditor.addEventListener("keydown", (event) => {
    if (event.key === "{" || event.key === "}") { 
        event.preventDefault();
        return;
    }

    if (!event.ctrlKey && !event.metaKey) {
        return;
    }

    if (event.code === "KeyB") {
        event.preventDefault();
        toggleTheoryAccent();
        return;
    }

    if (event.code === "KeyI" || event.code === "KeyU") {
        event.preventDefault();
    }
});

theoryCreateEditor.addEventListener("paste", (event) => { 
    event.preventDefault();

    const text = event.clipboardData.getData("text/plain").replace(/[{}]/g, "");

    document.execCommand("insertText", false, text);
});

theoryCreateEditor.addEventListener("drop", (event) => { 
    event.preventDefault();
});

theoryCreateImagesInput.addEventListener("change", () => { 
    addTheoryImages(theoryCreateImagesInput.files);
    theoryCreateImagesInput.value = "";
});

theoryCreateAdditionalInput.addEventListener("change", () => { 
    addTheoryImages(theoryCreateAdditionalInput.files);
    theoryCreateAdditionalInput.value = "";
});

theoryCreateDropArea.addEventListener("click", (event) => {
    if (
        event.target === theoryCreateImagesInput ||
        event.target === theoryCreateAdditionalInput ||
        event.target.closest(".remove-file")
    ) {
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
    addTheoryImages(event.dataTransfer.files);
});

cancelTheoryCreateButton.addEventListener("click", closeTheoryCreateModal);
closeTheoryCreateModalButton.addEventListener("click", closeTheoryCreateModal);

theoryModalCover.addEventListener("mousedown", (event) => {

    if (event.target !== theoryModalCover || !isTheoryCreateModalOpened) {
        return;
    }

    closeTheoryCreateModal();
});

theoryCreateForm.addEventListener("submit", (event) => { 
    event.preventDefault();

    const title = theoryCreateTitleInput.value.trim();
    const text = getTheoryEditorText(theoryCreateEditor).trim();

    if (!validateTheoryCreateData(title, text)) {
        return;
    }

    const formData = buildTheoryCreateFormData(text);

    for (const [key, value] of formData.entries()) {
        console.log(key, value);
    }
});

function setTheoryCreateImagesInputFiles() {
    const dataTransfer = new DataTransfer();

    theoryImages.forEach((image) => {
        dataTransfer.items.add(image.file);
    });

    theoryCreateImagesInput.files = dataTransfer.files;
}

function openTheoryPanelAfterReload() {
    if (sessionStorage.getItem("openTheoryPanel") !== "1") {
        return;
    }

    sessionStorage.removeItem("openTheoryPanel");
    document.getElementById("openTheoryPanelButton").click();
}

theoryCreateForm.addEventListener("submit", (event) => {
    event.preventDefault();

    const title = theoryCreateTitleInput.value.trim();
    const text = getTheoryEditorText(theoryCreateEditor).trim();

    if (!validateTheoryCreateData(title, text)) {
        return;
    }

    theoryCreateTextInput.value = text;
    setTheoryCreateImagesInputFiles();

    submitTheoryCreateButton.disabled = true;
    sessionStorage.setItem("openTheoryPanel", "1");

    theoryCreateForm.submit();
});


openTheoryPanelAfterReload();