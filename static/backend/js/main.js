// Opens and closes the menu on small screens.
const menuButton = document.getElementById("menu-button");
const sidebar = document.getElementById("sidebar");

menuButton.addEventListener("click", () => {
    const isOpen = sidebar.classList.toggle("open");
    menuButton.setAttribute("aria-expanded", isOpen);
});

// "Add another module" button: copies the empty form inside <template>.
document.querySelectorAll("[data-formset]").forEach((box) => {
    const total = box.querySelector(`[name="${box.dataset.formset}-TOTAL_FORMS"]`);
    const rows = box.querySelector("[data-rows]");
    const template = box.querySelector("template");

    box.querySelector("[data-add-row]").addEventListener("click", () => {
        rows.insertAdjacentHTML("beforeend", template.innerHTML.replaceAll("__prefix__", total.value));
        total.value = Number(total.value) + 1;
        rows.lastElementChild.querySelector("legend").textContent = `Module ${total.value}`;
        rows.lastElementChild.querySelector("input:not([type=hidden])").focus();
    });
});

// "Print or save as PDF" button on the receipt page.
document.getElementById("print-button")?.addEventListener("click", () => window.print());

// A big video needs time to upload. Tell the person to wait, and stop a second click.
document.querySelectorAll('form[enctype="multipart/form-data"]').forEach((form) => {
    const button = form.querySelector(".form-actions button[type=submit]");
    const text = button?.textContent;
    form.addEventListener("submit", () => {
        const hasFile = [...form.querySelectorAll("input[type=file]")].some((input) => input.files.length);
        if (!button || !hasFile) return;
        button.disabled = true;
        button.textContent = "Uploading... Keep this page open";
    });
    window.addEventListener("pageshow", () => {
        if (!button) return;
        button.disabled = false;
        button.textContent = text;
    });
});
