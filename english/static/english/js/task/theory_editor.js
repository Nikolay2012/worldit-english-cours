const THEORY_IMAGE_EXTENSIONS = ["png", "jpg", "jpeg"];
const THEORY_ACCENT_TAGS = ["B", "STRONG"];
const THEORY_PARAGRAPH_TAGS = ["DIV", "P"];
const THEORY_ACCENT_PATTERN = /(\{[^{}]+\})/;

let theoryImageId = 0;

document.execCommand("styleWithCSS", false, false);

function clearEmptyTheoryEditor(editor) {
    if (!editor.textContent.trim()) {
        editor.innerHTML = "";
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

function appendTheoryEditorLines(target, text) {
    text.split("\n").forEach((line, index) => {

        if (index > 0) {
            target.append(document.createElement("br"));
        }

        if (line) {
            target.append(document.createTextNode(line));
        }
    });
}

function setTheoryEditorText(editor, text) {
    editor.replaceChildren();

    text.split(THEORY_ACCENT_PATTERN).forEach((part) => {
        if (!part) {
            return;
        }

        if (!THEORY_ACCENT_PATTERN.test(part)) {
            appendTheoryEditorLines(editor, part);
            return;
        }

        const accent = document.createElement("b");
        appendTheoryEditorLines(accent, part.slice(1, -1));
        editor.append(accent);
    });
}

function handleTheoryEditorKeydown(event) {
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
}

function handleTheoryEditorPaste(event) {
    event.preventDefault();

    const text = event.clipboardData.getData(
        "text/plain").replace(/[{}]/g, "");

    document.execCommand("insertText", false, text);
}

function createTheoryImagesState() {
    return {
        images: [],
        deletedImageIds: new Set(),
    };
}

function isTheoryImage(file) {
    const extension = file.name.split(".").pop().toLowerCase();

    return THEORY_IMAGE_EXTENSIONS.includes(extension) && file.type.startsWith("image/");
}

function isTheoryImageAdded(state, file) {
    return state.images.some((image) =>
        image.file.name === file.name &&
        image.file.size === file.size &&
        image.file.lastModified === file.lastModified
    );
}

function createTheoryImageContainer(dropArea, url, fileName) {
    const container = document.createElement("div");
    container.classList.add("file-container");

    const removeButton = document.createElement("img");
    removeButton.classList.add("remove-file");
    removeButton.src = dropArea.dataset.removeIcon;
    removeButton.alt = "trash";

    const preview = document.createElement("img");
    preview.src = url;
    preview.alt = fileName;

    const name = document.createElement("p");
    name.textContent = fileName.slice(0, 10);

    container.append(removeButton, preview, name);
    dropArea.querySelector(".file-img-container").append(container);

    return container;
}

function renderTheoryImage(dropArea, image) {
    const container = createTheoryImageContainer(dropArea, image.url, image.file.name);
    container.dataset.newImageId = image.id;
}

function renderSavedTheoryImage(dropArea, image) {
    const container = createTheoryImageContainer(dropArea, image.url, image.name);
    container.dataset.imageId = image.id;
}

function addTheoryImages(state, dropArea, files) {
    const rejectedNames = [];

    Array.from(files).forEach((file) => {
        if (!isTheoryImage(file)) {
            rejectedNames.push(file.name);
            return;
        }

        if (isTheoryImageAdded(state, file)) {
            return;
        }

        const image = {
            id: theoryImageId++,
            file,
            url: URL.createObjectURL(file),
        };

        state.images.push(image);
        renderTheoryImage(dropArea, image);
    });

    if (rejectedNames.length) {
        showMessage(`Не вдалося додати: ${rejectedNames.join(", ")}. Підтримуються лише зображення .png, .jpg, .jpeg`);
    }
}

function removeTheoryImage(state, container) {

    if (container.dataset.imageId) {
        state.deletedImageIds.add(Number(container.dataset.imageId));
    } else {
        const id = Number(container.dataset.newImageId);
        const image = state.images.find((item) => item.id === id);

        if (image) {
            URL.revokeObjectURL(image.url);
        }

        state.images = state.images.filter((item) => item.id !== id);
    }

    container.remove();
}

function revokeTheoryImages(state) {
    state.images.forEach((image) => URL.revokeObjectURL(image.url));
    state.images = [];
}

function setTheoryImagesInputFiles(input, state) {
    const dataTransfer = new DataTransfer();

    state.images.forEach((image) => {
        dataTransfer.items.add(image.file);
    });

    input.files = dataTransfer.files;
}
