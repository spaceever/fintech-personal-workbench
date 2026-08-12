document.addEventListener("click", function (event) {
  document.querySelectorAll(".filter-multi-select[open]").forEach(function (dropdown) {
    if (!dropdown.contains(event.target)) {
      dropdown.removeAttribute("open");
    }
  });
});

function submitTodoNote(input) {
  const value = input.value.trim();
  const originalValue = input.dataset.originalValue || "";
  if (!value || value === originalValue) {
    input.value = originalValue;
    return;
  }
  input.form.submit();
}

function selectCalendarDay(calendarDay) {
  const date = calendarDay.dataset.calendarDate;
  const label = calendarDay.dataset.calendarLabel;
  const dateInput = document.querySelector(".personal-calendar-create .calendar-date-input");
  const titleInput = document.querySelector(".personal-calendar-create input[name='title']");
  const title = document.querySelector("[data-calendar-selected-title]");
  const count = document.querySelector("[data-calendar-selected-count]");
  const empty = document.querySelector("[data-calendar-empty]");
  let itemCount = 0;

  document.querySelectorAll(".personal-calendar-day.selected").forEach(function (day) {
    day.classList.remove("selected");
  });
  calendarDay.classList.add("selected");
  document.querySelectorAll("[data-calendar-item-date]").forEach(function (item) {
    const visible = item.dataset.calendarItemDate === date;
    item.hidden = !visible;
    if (visible) itemCount += 1;
  });
  if (dateInput) dateInput.value = date;
  if (title) title.textContent = label;
  if (count) count.textContent = `${itemCount} 项`;
  if (empty) empty.hidden = itemCount > 0;
  if (titleInput) titleInput.focus();
}

document.addEventListener("blur", function (event) {
  if (event.target.classList.contains("todo-note-title-input")) {
    submitTodoNote(event.target);
  }
}, true);

document.addEventListener("keydown", function (event) {
  if (event.target.classList.contains("todo-note-title-input") && event.key === "Enter") {
    event.preventDefault();
    submitTodoNote(event.target);
  }
});

document.addEventListener("click", function (event) {
  const calendarDay = event.target.closest(".personal-calendar-day");
  if (calendarDay) {
    selectCalendarDay(calendarDay);
    return;
  }

  const calendarEditToggle = event.target.closest(".calendar-item-edit-toggle");
  if (calendarEditToggle) {
    const item = calendarEditToggle.closest(".personal-calendar-item");
    const editor = item.querySelector(".personal-calendar-item-editor");
    editor.hidden = !editor.hidden;
    if (!editor.hidden) {
      editor.querySelector("input[name='title']").focus();
    }
    return;
  }

  const editToggle = event.target.closest("[data-note-edit-toggle]");
  const editCancel = event.target.closest("[data-note-edit-cancel]");
  const control = editToggle || editCancel;
  if (!control) {
    return;
  }
  const card = control.closest(".personal-note-card");
  const editor = card.querySelector(".personal-note-editor");
  const content = card.querySelector(".personal-note-content");
  const editing = Boolean(editToggle);
  editor.hidden = !editing;
  content.hidden = editing;
  if (editing) {
    editor.querySelector("textarea").focus();
  }
});
