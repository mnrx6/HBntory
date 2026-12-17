const page = document.querySelector(".hb-login");
const themeButton = document.getElementById("theme-button");
const languageButton = document.getElementById("language-button");

if (page && themeButton && languageButton) {

    let language = localStorage.getItem("hbntory-language") || "en";

    function updateThemeButton() {
        if (page.classList.contains("light-mode")) {
            themeButton.textContent =
                language === "ar" ? "الوضع الداكن" : "Dark Mode";
        } else {
            themeButton.textContent =
                language === "ar" ? "الوضع الفاتح" : "Light Mode";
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

        languageButton.textContent = language === "ar" ? "English" : "العربية";

        document.title =
            language === "ar" ? "تسجيل الدخول - HBntory" : "Login - HBntory";

        updateThemeButton();
    }

    themeButton.addEventListener("click", function () {
        page.classList.toggle("light-mode");

        if (page.classList.contains("light-mode")) {
            localStorage.setItem("hbntory-theme", "light");
        } else {
            localStorage.setItem("hbntory-theme", "dark");
        }

        updateThemeButton();
    });

    languageButton.addEventListener("click", function () {
        language = language === "ar" ? "en" : "ar";

        localStorage.setItem("hbntory-language", language);

        updateLanguage();
    });

    if (localStorage.getItem("hbntory-theme") === "light") {
        page.classList.add("light-mode");
    }

    updateLanguage();
}
