const theoryPanel = document.getElementById("theoryPanel");
const theoryPanelCover = document.getElementById("theoryPanelCover");
const openTheoryPanelButton = document.getElementById("openTheoryPanelButton");
const closeTheoryPanelButton = document.getElementById("closeTheoryPanelButton");


if (theoryPanel && openTheoryPanelButton) {
    openTheoryPanelButton.addEventListener("click", () => {
        setTheoryPanelOpen(true);
    });

    closeTheoryPanelButton.addEventListener("click", () => {
        setTheoryPanelOpen(false);
    });

    theoryPanelCover.addEventListener("click", () => {
        setTheoryPanelOpen(false);
    });

    document.addEventListener("keydown", (event) => {
        if (event.key === "Escape" && theoryPanel.classList.contains("is-open")) {
            setTheoryPanelOpen(false);
        }
    });
}

function setTheoryPanelOpen(isOpen) {
    theoryPanel.classList.toggle("is-open", isOpen);
    theoryPanelCover.classList.toggle("is-open", isOpen);
    document.body.classList.toggle("is-words-panel-open", isOpen);
}