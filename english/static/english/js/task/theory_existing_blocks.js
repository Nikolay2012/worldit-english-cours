const theoryExistingMenu = document.getElementById("theoryExistingMenu");
const theoryExistingSummary = document.getElementById("theoryExistingSummary");
const theoryExistingPreview = document.getElementById("theoryExistingPreview");

const theoryExistingBlocks = JSON.parse(
    document.getElementById("theoryExistingBlocksData").textContent
);

let selectedTheoryBlockIds = [];

function getAvailableTheoryBlocks() {
    const attachedIds = getAttachedTheoryIds();

    return theoryExistingBlocks.filter((block) => !attachedIds.includes(block.id));
}

function getSelectedTheoryBlocks() {
    return selectedTheoryBlockIds.map(
        (id) => theoryExistingBlocks.find((block) => block.id === id)
    );
}

function createTheoryPreviewTitle(item) {
    const title = document.createElement("h2");
    title.classList.add("theory-title");
    title.textContent = item.text;

    return title;
}

function createTheoryPreviewText(item) {
    const text = document.createElement("p");
    text.classList.add("theory-text");

    item.parts.forEach((part) => {
        if (!part.accent) {
            text.append(part.text);
            return;
        }

        const accent = document.createElement("span");
        accent.classList.add("is-accent");
        accent.textContent = part.text;
        text.append(accent);
    });

    return text;
}

function createTheoryPreviewImage(item) {
    const image = document.createElement("img");
    image.classList.add("theory-image");
    image.src = item.src;
    image.alt = item.alt;

    return image;
}

function createTheoryPreviewItem(item) {

    if (item.type === "title") {
        return createTheoryPreviewTitle(item);
    }

    if (item.type === "text") {
        return createTheoryPreviewText(item);
    }

    return createTheoryPreviewImage(item);
}

function createTheoryPreviewBlock(block) {
    const container = document.createElement("div");
    container.classList.add("theory-block");
    container.append(...block.items.map(createTheoryPreviewItem));

    return container;
}

function renderTheoryExistingMenu(availableBlocks) {
    const placeholder = new Option("Оберіть блоки теорії:", "", false, false);
    placeholder.disabled = true;

    const options = availableBlocks.map((block) => {
        const isSelected = selectedTheoryBlockIds.includes(block.id);

        return new Option(`${isSelected ? "✓ " : ""}${block.title}`, block.id);
    });

    theoryExistingMenu.replaceChildren(placeholder, ...options);
    theoryExistingMenu.selectedIndex = -1;
    theoryExistingMenu.disabled = !availableBlocks.length;
}

function renderTheoryExistingSummary(availableBlocks, selectedBlocks) {
    theoryExistingSummary.classList.toggle("is-empty", !selectedBlocks.length);

    if (selectedBlocks.length) {
        theoryExistingSummary.textContent = selectedBlocks.map((block) => block.title).join(", ");
        return;
    }

    theoryExistingSummary.textContent = availableBlocks.length
        ? "Оберіть блоки теорії"
        : "Немає доступних блоків теорії";
}

function updateTheoryExistingBlocks() {
    const availableBlocks = getAvailableTheoryBlocks();
    const selectedBlocks = getSelectedTheoryBlocks();

    renderTheoryExistingMenu(availableBlocks);
    renderTheoryExistingSummary(availableBlocks, selectedBlocks);
    theoryExistingPreview.replaceChildren(...selectedBlocks.map(createTheoryPreviewBlock));
}

function resetTheoryExistingBlocks() {
    selectedTheoryBlockIds = [];
    updateTheoryExistingBlocks();
}

function toggleTheoryExistingBlock(id) {
    if (selectedTheoryBlockIds.includes(id)) {
        selectedTheoryBlockIds = selectedTheoryBlockIds.filter((item) => item !== id);
    } else {
        selectedTheoryBlockIds.push(id);
    }

    updateTheoryExistingBlocks();
}

theoryExistingMenu.addEventListener("change", () => {
    toggleTheoryExistingBlock(Number(theoryExistingMenu.value));
});
