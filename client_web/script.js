const API_URL = "/query";

const chatForm = document.getElementById("chat-form");
const questionInput = document.getElementById("question");
const chatMessages = document.getElementById("chat-messages");
const sendButton = document.getElementById("send-button");
const suggestions = document.querySelectorAll(".suggestion");

let isLoading = false;

function parseRow(line) {
    return line.trim()
        .replace(/^\||\|$/g, "")
        .split("|")
        .map(cell => cell.trim());
}

function formatAnswer(text, message) {
    const lines = text.split("\n");

    let i = 0;

    while (i < lines.length) {
        const line = lines[i];

        if (
            line.includes("|") &&
            i + 1 < lines.length &&
            parseRow(line).length === parseRow(lines[i + 1]).length &&
            parseRow(lines[i + 1]).every(cell => /^:?-{3,}:?$/.test(cell))
        ) {
            const table = document.createElement("table");
            const thead = document.createElement("thead");
            const tbody = document.createElement("tbody");
            const headerRow = document.createElement("tr");

            const headers = parseRow(line);

            headers.forEach(function (header) {
                const th = document.createElement("th");
                th.textContent = header;
                headerRow.appendChild(th);
            });

            thead.appendChild(headerRow);
            table.appendChild(thead);

            i += 2;

            while (
                i < lines.length &&
                lines[i].includes("|") &&
                parseRow(lines[i]).length === headers.length
            ) {
                const row = document.createElement("tr");
                const cells = parseRow(lines[i]);

                cells.forEach(function (cell) {
                    const td = document.createElement("td");
                    td.textContent = cell;
                    row.appendChild(td);
                });

                tbody.appendChild(row);

                i++;
            }

            table.appendChild(tbody);
            message.appendChild(table);

        } else {
            message.appendChild(
                document.createTextNode(line + "\n")
            );

            i++;
        }
    }
}

// Add a message to the chat
function addMessage(text, type) {
    const message = document.createElement("div");

    message.classList.add("message", type);

    if (type === "assistant") {
        formatAnswer(text, message);
    } else {
        message.textContent = text;
    }

    chatMessages.appendChild(message);

    chatMessages.scrollTop = chatMessages.scrollHeight;

    return message;
}


// Control the loading state
function setLoading(status) {
    isLoading = status;

    questionInput.disabled = status;
    sendButton.disabled = status;

    sendButton.textContent = status ? "Waiting..." : "Send";

    suggestions.forEach(function (button) {
        button.disabled = status;
    });
}


// Send a question to the REST API
async function sendQuestion(question) {
    question = question.trim();

    if (!question || isLoading) {
        return;
    }

    addMessage(question, "user");

    questionInput.value = "";

    setLoading(true);

    const loadingMessage = addMessage(
        "Checking inventory...",
        "assistant"
    );

    loadingMessage.classList.add("loading");

    try {
        const response = await fetch(API_URL, {
            method: "POST",

            headers: {
                "Content-Type": "application/json"
            },

            body: JSON.stringify({
                question: question
            })
        });

        const data = await response.json();

        if (!response.ok) {
            throw new Error(
                typeof data.detail === "string"
                    ? data.detail
                    : "Unable to process your request."
            );
        }

        if (typeof data.answer !== "string" || !data.answer.trim()) {
            throw new Error("No response received from AI assistant.");
        }

        addMessage(data.answer, "assistant");

    } catch (error) {
        addMessage(
            error instanceof TypeError
                ? "Unable to connect to the AI service."
                : error.message,
            "error"
        );

    } finally {
        loadingMessage.remove();

        setLoading(false);

        questionInput.focus();

        chatMessages.scrollTop = chatMessages.scrollHeight;
    }
}


// Handle form submission
chatForm.addEventListener("submit", function (event) {
    event.preventDefault();

    sendQuestion(questionInput.value);
});


// Handle suggested questions
suggestions.forEach(function (button) {
    button.addEventListener("click", function () {
        sendQuestion(button.textContent);
    });
});