const page = document.querySelector(".hb-login, .hb-admin");
const themeButton = document.getElementById("theme-button");
const languageButton = document.getElementById("language-button");

if (page && themeButton && languageButton) {

    const isAdmin = page.classList.contains("hb-admin");

    let language = localStorage.getItem("hbntory-language") || "en";
    let theme = localStorage.getItem("hbntory-theme");

    if (!theme) {
        theme = isAdmin ? "light" : "dark";
    }

    function updateButton(button, label) {
        button.textContent = label;
        button.title = label;
        button.setAttribute("aria-label", label);
    }

    function updateTheme() {

        page.classList.toggle("light-mode", theme === "light");

        if (theme === "light") {
            updateButton(
                themeButton,
                language === "ar" ? "الوضع الداكن" : "Dark Mode"
            );
        } else {
            updateButton(
                themeButton,
                language === "ar" ? "الوضع الفاتح" : "Light Mode"
            );
        }
    }

    function updateLanguage() {

        document.documentElement.lang = language;
        document.documentElement.dir = language === "ar" ? "rtl" : "ltr";

        page.querySelectorAll("[data-en]").forEach(function (element) {
            element.textContent = element.getAttribute("data-" + language);
        });

        page.querySelectorAll("[data-placeholder-en]").forEach(function (input) {
            input.placeholder = input.getAttribute(
                "data-placeholder-" + language
            );
        });

        updateButton(
            languageButton,
            language === "ar" ? "English" : "العربية"
        );

        if (isAdmin) {
            document.title =
                language === "ar" ? "لوحة المدير - HBntory" : "Admin - HBntory";
        } else {
            document.title =
                language === "ar" ? "تسجيل الدخول - HBntory" : "Login - HBntory";
        }

        updateTheme();
    }

    themeButton.addEventListener("click", function () {
        theme = theme === "light" ? "dark" : "light";
        localStorage.setItem("hbntory-theme", theme);
        updateTheme();
    });

    languageButton.addEventListener("click", function () {
        language = language === "ar" ? "en" : "ar";
        localStorage.setItem("hbntory-language", language);
        updateLanguage();
    });

    updateLanguage();
}


/* Employee filters */

const search = document.getElementById("employee-search");
const branchFilter = document.getElementById("branch-filter");
const statusFilter = document.getElementById("status-filter");

if (search && branchFilter && statusFilter) {

    const rows = document.querySelectorAll(".admin-table tbody tr");

    function filterEmployees() {

        rows.forEach(function (row) {

            const username = row.dataset.username.toLowerCase();

            const matchesSearch =
                username.includes(search.value.toLowerCase());

            const matchesBranch =
                branchFilter.value === "all" ||
                branchFilter.value === row.dataset.branch;

            const matchesStatus =
                statusFilter.value === "all" ||
                statusFilter.value === row.dataset.status;

            row.hidden = !(
                matchesSearch && matchesBranch && matchesStatus
            );

        });
    }

    search.addEventListener("input", filterEmployees);
    branchFilter.addEventListener("change", filterEmployees);
    statusFilter.addEventListener("change", filterEmployees);

}
