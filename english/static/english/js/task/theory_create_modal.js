const theoryCreateModal = document.getElementById("theoryCreateModal");
const theoryCreateForm = document.getElementById("theoryCreateForm");
const theoryCreateEditor = document.getElementById("theoryCreateEditor");
const cancelTheoryCreateButton = document.getElementById("cancelTheoryCreateButton");
const closeTheoryCreateModalButton = document.getElementById("closeTheoryCreateModalButton");
const theoryModalCover = document.getElementById("modalCover");


let isTheoryCreateModalOpened = false;


theoryModalCover.addEventListener("mousedown", (event) => {
    if (event.target !== theoryModalCover || !isTheoryCreateModalOpened) {
        return;
    }

    closeTheoryCreateModal();
});

function resetTheoryCreateModal() {
    theoryCreateForm.reset();
    theoryCreateEditor.innerHTML = "";
    theoryCreateModal.querySelector(".file-img-container").innerHTML = "";
}

function openTheoryCreateModal() {
    resetTheoryCreateModal();
    document.getElementById("closeTheoryPanelButton").click();
    openModal(theoryCreateModal);
    isTheoryCreateModalOpened = true;
}

function closeTheoryCreateModal() {
    closeModal();
    document.getElementById("openTheoryPanelButton").click();
    isTheoryCreateModalOpened = false;
}

document.addEventListener("click", (event) => {
    if (event.target.closest("#openTheoryCreateModalButton")) {
        openTheoryCreateModal();
    }
});

cancelTheoryCreateButton.addEventListener("click", closeTheoryCreateModal);
closeTheoryCreateModalButton.addEventListener("click", closeTheoryCreateModal);

theoryCreateForm.addEventListener("submit", (event) => {
    event.preventDefault();
});

function clearEmptyTheoryEditor() {
    if (!theoryCreateEditor.textContent.trim()) {
        theoryCreateEditor.innerHTML = "";
    }
}

function toggleTheoryAccent() {
    // ставим stylewithcss на false, чтобы оформление текста происходило через теги, например <b></b>
    // а не через стили, например font-weight: bold
    // нужны именно теги, потому что потом JS будет искать места выделенного текста и преобразовывать
    // <b></b> в {}, ведь с помощью {} выделяется текст на сервере
    document.execCommand("styleWithCSS", false, false);
    // переключаем жирное оформление шрифта
    document.execCommand("bold");
}


theoryCreateEditor.addEventListener("input", clearEmptyTheoryEditor);

theoryCreateEditor.addEventListener("keydown", (event) => {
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
