const taskCreateModal = document.getElementById("taskCreateModal");
const taskCreateForm = document.getElementById("taskCreateForm");
const taskCreateNameInput = document.getElementById("taskCreateNameInput");
const taskCreateBlockSelect = document.getElementById("taskCreateBlockSelect");
const taskCreateLessonInput = document.getElementById("taskCreateLessonInput");
const submitTaskCreateButton = document.getElementById("submitTaskCreateButton");
const cancelTaskCreateButton = document.getElementById("cancelTaskCreateButton");
const closeTaskCreateModalButton = document.getElementById("closeTaskCreateModalButton");

function getCheckedTaskType() {
    return taskCreateForm.querySelector(".task-create-type-input:checked");
}

function updateTaskCreateSubmitState() {
    submitTaskCreateButton.disabled =
        !taskCreateNameInput.value.trim() || !getCheckedTaskType() || !taskCreateBlockSelect.value;
}

function openTaskCreateModal(lessonId) {
    taskCreateForm.reset();
    taskCreateLessonInput.value = lessonId;

    updateTaskCreateSubmitState();
    openModal(taskCreateModal);
}

function closeTaskCreateModal() {
    closeModal(taskCreateModal);
    taskCreateLessonInput.value = "";
}

function collectTaskCreateData() {
    
    return {
        lesson: taskCreateLessonInput.value,
        type: getCheckedTaskType().value,
        name: taskCreateNameInput.value.trim(),
        block: taskCreateBlockSelect.value,
    };
}

document.addEventListener("click", (event) => {
    const button = event.target.closest("[data-open-task-create]");

    if (!button) {
        return;
    }

    openTaskCreateModal(Number(button.dataset.lessonId));
});

if (taskCreateForm) {
    taskCreateForm.addEventListener("input", updateTaskCreateSubmitState);
    taskCreateForm.addEventListener("change", updateTaskCreateSubmitState);
}

if (cancelTaskCreateButton) {
    cancelTaskCreateButton.addEventListener("click", closeTaskCreateModal);
}
if (cancelTaskCreateButton) {
    closeTaskCreateModalButton.addEventListener(
        "click", 
        closeTaskCreateModal
    );
}

if (taskCreateForm) {
    taskCreateForm.addEventListener("submit", (event) => {
    
        if (submitTaskCreateButton.disabled) {
            event.preventDefault();
            return;
        }
    });
}