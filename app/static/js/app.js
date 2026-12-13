document.addEventListener("DOMContentLoaded", function () {
  // Mobile sidebar toggle
  const toggleBtn = document.getElementById("sidebarToggle");
  const sidebar = document.getElementById("appSidebar");
  if (toggleBtn && sidebar) {
    toggleBtn.addEventListener("click", function () {
      sidebar.classList.toggle("show");
    });
  }

  // Confirmation modal / prompt for destructive forms
  document.querySelectorAll("form[data-confirm]").forEach(function (form) {
    form.addEventListener("submit", function (e) {
      const msg = form.getAttribute("data-confirm") || "Are you sure?";
      if (!window.confirm(msg)) {
        e.preventDefault();
      }
    });
  });

  // Kanban Drag-and-Drop
  const kanbanCards = document.querySelectorAll(".kanban-card[draggable='true']");
  const kanbanCols = document.querySelectorAll(".kanban-col[data-status]");
  const csrfMeta = document.querySelector("meta[name='csrf-token']");
  const csrfToken = csrfMeta ? csrfMeta.getAttribute("content") : "";

  let draggedTaskId = null;

  kanbanCards.forEach(function (card) {
    card.addEventListener("dragstart", function (e) {
      draggedTaskId = card.getAttribute("data-task-id");
      e.dataTransfer.setData("text/plain", draggedTaskId);
      card.style.opacity = "0.6";
    });
    card.addEventListener("dragend", function () {
      card.style.opacity = "1";
    });
  });

  kanbanCols.forEach(function (col) {
    col.addEventListener("dragover", function (e) {
      e.preventDefault();
      col.classList.add("drag-over");
    });
    col.addEventListener("dragleave", function () {
      col.classList.remove("drag-over");
    });
    col.addEventListener("drop", function (e) {
      e.preventDefault();
      col.classList.remove("drag-over");
      const taskId = e.dataTransfer.getData("text/plain") || draggedTaskId;
      const newStatus = col.getAttribute("data-status");
      if (!taskId || !newStatus) return;

      fetch(`/tasks/${taskId}/status`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          "X-CSRFToken": csrfToken,
        },
        body: JSON.stringify({ status: newStatus }),
      })
        .then((res) => {
          if (!res.ok) throw new Error("Failed to update status");
          return res.json();
        })
        .then(() => {
          window.location.reload();
        })
        .catch(() => {
          alert("Could not move task. Check permissions or try the status dropdown.");
        });
    });
  });
});
