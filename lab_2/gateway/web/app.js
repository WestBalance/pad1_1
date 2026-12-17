const $ = (selector) => document.querySelector(selector);
const app = $("#app"),
  modal = $("#modal");
const states = {
  TODO: "К выполнению",
  IN_PROGRESS: "В работе",
  DONE: "Готово",
};
const priorities = { LOW: "Низкий", MEDIUM: "Средний", HIGH: "Высокий" };
const paths = {
  plus: "M12 5v14M5 12h14",
  close: "M6 6l12 12M6 18L18 6",
  bell: "M5 10a7 7 0 0114 0v4l2 3H3l2-3zM10 20q2 3 4 0",
  folder: "M3 6q0-2 2-2h5l2 3h8q1 0 1 2v9q0 2-2 2H5q-2 0-2-2z",
  edit: "M4 16L17 3l4 4L8 20l-5 1zM14 6l4 4",
  trash: "M3 6h18M6 6l1 15h10l1-15M9 6V3h6v3M10 10v7M14 10v7",
  arrow: "M4 12h16m-6-6 6 6-6 6",
  check: "M4 12l5 5 11-11",
  exit: "M10 4H4v16h6M9 12h12m-5-5 5 5-5 5",
  search: "M17 10a7 7 0 11-14 0 7 7 0 0114 0M15 15l6 6",
  board: "M3 4h18v16H3zM9 4v16M15 4v16",
};
const icon = (name) =>
  `<svg aria-hidden="true" width="19" height="19" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linejoin="round" stroke-linecap="round"><path d="${paths[name]}"/></svg>`;
const logo = `<div class="logo"><b>${icon("check")}</b>TaskFlow</div>`;
const esc = (value) =>
  String(value ?? "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;");
const date = (value) =>
  new Date(value).toLocaleString("ru", {
    day: "numeric",
    month: "short",
    hour: "2-digit",
    minute: "2-digit",
  });
const button = (action, label, symbol, style = "", id = "") =>
  `<button type="button" class="${style}" data-action="${action}" data-id="${id}" title="${esc(label)}" aria-label="${esc(label)}">${symbol ? icon(symbol) : ""}${style.includes("square") ? "" : esc(label)}</button>`;
let user,
  projects = [],
  current,
  tasks = [],
  notices = [],
  comments = [],
  timer,
  messageTimer;
let token = sessionStorage.token;
const errors = {
  "Invalid credentials": "Проверьте email и пароль.",
  "Email already registered": "Этот email уже зарегистрирован.",
  "Remove tasks first": "Сначала удалите задачи проекта.",
  "Remove comments first": "Сначала удалите комментарии задачи.",
  "Invalid request data": "Проверьте заполненные поля.",
  "Resource not found": "Запись уже удалена.",
  "Service unavailable": "Один из сервисов недоступен. Повторите позже.",
  "Service timeout": "Сервис не ответил вовремя.",
};
function toast(text) {
  clearTimeout(messageTimer);
  const box = $("#toast");
  box.textContent = text;
  box.hidden = false;
  messageTimer = setTimeout(() => (box.hidden = true), 3600);
}
async function api(path, method = "GET", data) {
  const headers = { "Content-Type": "application/json" };
  const saved = token;
  if (saved) headers.Authorization = "Bearer " + saved;
  const response = await fetch("/api/" + path, {
    method,
    headers,
    body: JSON.stringify(data),
  });
  if (response.status === 204) return;
  const result = await response.json();
  if (!response.ok) {
    if (response.status === 401 && saved && saved === token) {
      logout();
      throw Error("Сессия истекла. Войдите снова.");
    }
    throw Error(
      errors[result.detail] ||
        "Ошибка запроса (" + response.status + "). Попробуйте ещё раз.",
    );
  }
  return result;
}
function showError(error) {
  const box = modal.open
    ? modal.querySelector(".error")
    : app.querySelector(".error");
  const text =
    error instanceof TypeError
      ? "Ошибка соединения. Проверьте доступность сервера."
      : error.message;
  if (box) box.textContent = text;
  else toast(text);
}
function auth(register = false) {
  app.innerHTML = `<section class="login">
    <div class="entry">${logo}<form id="auth" data-mode="${register ? "register" : "login"}">
      <h1>${register ? "Создать аккаунт" : "Вход в TaskFlow"}</h1>
      <p>${register ? "Организуйте свои проекты и задачи." : "Войдите, чтобы продолжить работу."}</p>
      ${register ? '<label>Имя<input name="name" autocomplete="name" maxlength="200" placeholder="Анна" required></label>' : ""}
      <label>Электронная почта<input name="email" type="email" autocomplete="email" required placeholder="name@example.com"></label>
      <label>Пароль<input name="password" type="password" minlength="8" maxlength="256" autocomplete="${register ? "new" : "current"}-password" required placeholder="Минимум 8 символов"></label>
      <div class="error" role="alert"></div>
      <button class="primary">${register ? "Создать аккаунт" : "Войти"} ${icon("arrow")}</button>
      <footer>${register ? "Уже есть аккаунт?" : "Нет аккаунта?"} ${button(register ? "login" : "register", register ? "Войти" : "Зарегистрироваться", null, "link")}</footer>
    </form><small>TaskFlow · Управление проектами</small></div>
    <div class="art" aria-hidden="true">
      <div class="orbit"></div>
      <div class="sample"><small>ПРОЕКТ &nbsp; / &nbsp; 01</small><h2>Запуск продукта</h2>
        <div class="progress"><i style="width:66%"></i></div>
        <p><b>${icon("check")}</b>Исследование</p><p><b>${icon("check")}</b>Прототип</p><p><b></b>Презентация</p>
        <strong>${icon("check")}</strong>
      </div>
      <h2>От идеи до результата</h2><span>Проекты, задачи и обсуждения в одном месте.</span>
    </div></section>`;
}
function logout() {
  clearInterval(timer);
  delete sessionStorage.token;
  token = user = current = null;
  tasks = [];
  notices = [];
  projects = [];
  comments = [];
  modal.close();
  auth();
}
function open(title, content) {
  modal.innerHTML = `<header><h2>${esc(title)}</h2>${button("close", "Закрыть", "close", "square")}</header>${content}<div role="alert" class="error"></div>`;
  if (!modal.open) modal.showModal();
}
async function start() {
  user = await api("users/me");
  await loadProjects(sessionStorage.project);
  clearInterval(timer);
  timer = setInterval(() => {
    if (!document.hidden) refreshNotices().catch(showError);
  }, 10000);
  await refreshNotices();
}
async function loadProjects(id) {
  projects = await api("projects");
  await selectProject(projects.find((p) => p.id === id) || projects[0]);
}
async function selectProject(project) {
  const list = project ? await api("tasks?project_id=" + project.id) : [];
  current = project;
  sessionStorage.project = project?.id || "";
  tasks = list;
  render();
}
function render() {
  app.innerHTML = `<section class="workspace"><aside>${logo}
    <nav>${button("notifications", "Уведомления", "bell")}<span id="counter"></span></nav>
    <div class="row"><small>МОИ ПРОЕКТЫ</small>${button("newProject", "Создать проект", "plus", "square")}</div>
    <div class="projects">${projects.map((p) => button("project", p.title, "folder", p.id === current?.id ? "active" : "", p.id)).join("")}</div>
    <div class="account"><button data-action="profile"><b>${esc(user.name[0].toUpperCase())}</b><span>${esc(user.name)}<small>${esc(user.email)}</small></span></button>${button("logout", "Выйти", "exit", "square")}</div>
  </aside>
  <section class="content">${
    current
      ? `<div class="row top"><span>${icon("board")} Доска проекта</span>${button("newTask", "Новая задача", "plus", "primary")}</div>
    <header><h1>${esc(current.title)}</h1>${button("editProject", "Изменить проект", "edit", "square")}${button("deleteProject", "Удалить проект", "trash", "square")}</header>
    <p class="description">${esc(current.description)}</p>
    <div class="row tools"><label class="search">${icon("search")}<input id="search" type="search" placeholder="Поиск задач" aria-label="Поиск задач"></label><span id="progress"></span></div>
    <div id="board"></div>`
      : `<section class="empty"><b>${icon("folder")}</b><h1>Создайте первый проект</h1><p>Внутри проекта вы сможете добавлять задачи и отслеживать их выполнение.</p>${button("newProject", "Создать проект", "plus", "primary")}</section>`
  }
  </section></section>`;
  updateCounter();
  if (current) board();
}
function board() {
  const query = $("#search").value.toLowerCase();
  const done = tasks.filter((t) => t.status === "DONE").length;
  $("#progress").innerHTML =
    `Готово ${done} из ${tasks.length}<div class="progress"><i style="width:${(100 * done) / (tasks.length || 1)}%"></i></div>`;
  $("#board").innerHTML = Object.entries(states)
    .map(([status, name]) => {
      const items = tasks.filter(
        (t) =>
          t.status === status &&
          (t.title + " " + t.description).toLowerCase().includes(query),
      );
      return `<section class="column ${status}" data-state="${status}"><header><i></i>${name}<small>${items.length}</small>${button("newTask", "Добавить задачу", "plus", "square", status)}</header>
      ${items
        .map(
          (
            t,
          ) => `<button class="card" data-action="task" data-id="${t.id}" draggable="true">
        <small class="${t.priority}">${priorities[t.priority]} приоритет</small><strong>${esc(t.title)}</strong>
        ${t.description ? `<span>${esc(t.description)}</span>` : ""}<time>${date(t.created_at)}</time></button>`,
        )
        .join("")}
      ${button("newTask", "Добавить задачу", "plus", "add", status)}</section>`;
    })
    .join("");
}

const options = (list, value) =>
  Object.entries(list)
    .map(
      ([key, name]) =>
        `<option value="${key}" ${key === value ? "selected" : ""}>${name}</option>`,
    )
    .join("");
function editor(task, item, status) {
  const type = task ? "задачу" : "проект";
  open(
    (item ? "Изменить " : "Создать ") + type,
    `<form id="${task ? "taskForm" : "projectForm"}" data-id="${item?.id || ""}">
    <label>Название<input name="title" maxlength="200" value="${esc(item?.title)}" required></label>
    <label>Описание<textarea name="description" maxlength="5000">${esc(item?.description)}</textarea></label>
    ${
      task
        ? `<div class="row"><label>Статус<select name="status">${options(states, item?.status || status)}</select></label>
    <label>Приоритет<select name="priority">${options(priorities, item?.priority || "MEDIUM")}</select></label></div>`
        : ""
    }
    <footer>${task && item ? button("deleteTask", "Удалить", "trash", "danger", item.id) : ""}<button class="primary">${item ? "Сохранить" : "Создать"}</button></footer>
    </form>${
      task && item
        ? `<hr><h3>Комментарии</h3><section id="comments"></section>
    <form id="comment" data-id="${item.id}"><textarea name="text" required maxlength="3000" placeholder="Напишите комментарий"></textarea><footer><button>Отправить</button></footer></form>`
        : ""
    }`,
  );
}
async function loadComments(id) {
  const list = await api("comments?task_id=" + id);
  if ($("#comment")?.dataset.id !== id) return;
  comments = list;
  $("#comments").innerHTML = list
    .map(
      (c) =>
        `<article><header><small>${esc(user.name)} · ${date(c.created_at)}</small>${button("editComment", "Изменить комментарий", "edit", "square", c.id)}${button("deleteComment", "Удалить комментарий", "trash", "square", c.id)}</header><p>${esc(c.text)}</p></article>`,
    )
    .join("");
}
function updateCounter() {
  const count = notices.filter((n) => !n.is_read).length;
  if ($("#counter")) $("#counter").textContent = count || "";
}
async function refreshNotices() {
  const saved = token;
  const data = await api("notifications");
  if (saved !== token) return;
  notices = data;
  updateCounter();
  if (modal.open && $("#notices")) renderNotices();
}
function renderNotices() {
  $("#notices").innerHTML =
    notices
      .map(
        (n) =>
          `<article><p>${esc(n.text)}</p><div class="row"><small>${date(n.created_at)}</small>${n.is_read ? "Прочитано" : button("read", "Прочитано", "check", "link", n.id)}</div></article>`,
      )
      .join("") || "<p>Уведомлений пока нет.</p>";
}
async function action(kind, id) {
  switch (kind) {
    case "logout":
      return logout();
    case "login":
    case "register":
      return auth(kind === "register");
    case "close":
      return modal.close();
    case "project":
      return selectProject(projects.find((p) => p.id === id));
    case "newProject":
    case "editProject":
      return editor(false, kind === "editProject" ? current : null);
    case "newTask":
      return editor(true, null, id);
    case "task":
      editor(
        true,
        tasks.find((t) => t.id === id),
      );
      return loadComments(id);
    case "profile":
      return open(
        "Мой профиль",
        `<form id="profile"><p>${esc(user.email)} · ${date(user.created_at)}</p><label>Имя<input name="name" value="${esc(user.name)}" maxlength="200" required></label><footer><button class="primary">Сохранить</button></footer></form>`,
      );
    case "deleteProject":
      if (!confirm("Удалить проект?")) return;
      await api("projects/" + current.id, "DELETE");
      return loadProjects();
    case "deleteTask":
      if (!confirm("Удалить задачу?")) return;
      await api("tasks/" + id, "DELETE");
      modal.close();
      return selectProject(current);
    case "editComment":
      $("#comment").dataset.edit = id;
      $("#comment").text.value = comments.find((c) => c.id === id).text;
      $("#comment button").textContent = "Сохранить комментарий";
      $("#comment").text.focus();
      return;
    case "deleteComment":
      if (!confirm("Удалить комментарий?")) return;
      await api("comments/" + id, "DELETE");
      if ($("#comment").dataset.edit === id) resetComment($("#comment"));
      return loadComments($("#comment").dataset.id);
    case "notifications":
      open("Уведомления", '<div id="notices"></div>');
      renderNotices();
      return refreshNotices();
    case "read":
      await api("notifications/" + id + "/read", "PATCH");
      return refreshNotices();
  }
}
function resetComment(form) {
  form.reset();
  delete form.dataset.edit;
  form.querySelector("button").textContent = "Отправить";
}
async function submit(form) {
  const data = Object.fromEntries(new FormData(form));
  const { id, edit } = form.dataset;
  for (const key of ["title", "text", "name"]) {
    if (key in data && !data[key].trim())
      throw Error("Заполните обязательные поля.");
  }
  switch (form.id) {
    case "auth":
      if (form.dataset.mode === "register")
        await api("auth/register", "POST", data);
      delete data.name;
      token = sessionStorage.token = (
        await api("auth/login", "POST", data)
      ).access_token;
      return start();
    case "profile":
      user = await api("users/me", "PATCH", data);
      modal.close();
      return render();
    case "projectForm": {
      const project = await api(
        id ? "projects/" + id : "projects",
        id ? "PATCH" : "POST",
        data,
      );
      modal.close();
      return loadProjects(project.id);
    }
    case "taskForm":
      if (!id) data.project_id = current.id;
      await api(id ? "tasks/" + id : "tasks", id ? "PATCH" : "POST", data);
      modal.close();
      await selectProject(current);
      if (!id)
        setTimeout(() => {
          if (token) refreshNotices().catch(showError);
        }, 1200);
      return;
    case "comment":
      if (!edit) data.task_id = id;
      await api(
        edit ? "comments/" + edit : "comments",
        edit ? "PATCH" : "POST",
        data,
      );
      resetComment(form);
      return loadComments(id);
  }
}
document.addEventListener("submit", async (event) => {
  event.preventDefault();
  const button = event.submitter;
  if (button) button.disabled = true;
  try {
    await submit(event.target);
  } catch (error) {
    showError(error);
  } finally {
    if (button) button.disabled = false;
  }
});
document.addEventListener("click", (event) => {
  const el = event.target.closest("[data-action]");
  if (el) action(el.dataset.action, el.dataset.id).catch(showError);
});
document.addEventListener("input", (event) => {
  if (event.target.id === "search") board();
});
app.ondragstart = (event) => {
  const card = event.target.closest(".card");
  if (card) event.dataTransfer.setData("text/plain", card.dataset.id);
};
app.ondragover = (event) => {
  if (event.target.closest(".column")) event.preventDefault();
};
app.ondrop = async (event) => {
  event.preventDefault();
  const status = event.target.closest(".column")?.dataset.state;
  const task = tasks.find(
    (t) => t.id === event.dataTransfer.getData("text/plain"),
  );
  if (!task || !status || status === task.status) return;
  try {
    await api("tasks/" + task.id, "PATCH", { status });
    task.status = status;
    board();
  } catch (error) {
    showError(error);
  }
};
if (token)
  start().catch((error) => {
    if (!user || !app.children.length) auth();
    showError(error);
  });
else auth();
