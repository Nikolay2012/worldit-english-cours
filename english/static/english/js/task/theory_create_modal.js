const theoryCreateModal = document.getElementById("theoryCreateModal");
const theoryCreateForm = document.getElementById("theoryCreateForm");
const theoryCreateEditor = document.getElementById("theoryCreateEditor");
const cancelTheoryCreateButton = document.getElementById("cancelTheoryCreateButton");
const closeTheoryCreateModalButton = document.getElementById("closeTheoryCreateModalButton");

function resetTheoryCreateModal() {
    theoryCreateForm.reset();
    theoryCreateEditor.innerHTML = "";
    theoryCreateModal.querySelector(".file-img-container").innerHTML = "";
}

function openTheoryCreateModal() {
    resetTheoryCreateModal();
    document.getElementById("closeTheoryPanelButton").click();
    openModal(theoryCreateModal);
}

function closeTheoryCreateModal() {
    closeModal();
    document.getElementById("openTheoryPanelButton").click();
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
