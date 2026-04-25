// static/main.js

// Global variable to store the selected file
let selectedFile = null;

// Get references to the drop zone and hidden file input
const dropZone = document.getElementById("dropZone");
const fileInput = document.getElementById("pdfFile");

// When the drop zone is clicked, trigger the hidden file input
dropZone.addEventListener("click", () => {
  fileInput.click();
});

// When a file is selected via the file input, update the drop zone text and store the file
fileInput.addEventListener("change", function () {
  if (this.files.length) {
    selectedFile = this.files[0];
    dropZone.textContent = "Ausgewählte Datei: " + selectedFile.name;
  }
});

// Handle drag events for the drop zone
dropZone.addEventListener("dragover", (e) => {
  e.preventDefault();
  dropZone.classList.add("dragover");
});

dropZone.addEventListener("dragleave", (e) => {
  e.preventDefault();
  dropZone.classList.remove("dragover");
});

dropZone.addEventListener("drop", (e) => {
  e.preventDefault();
  dropZone.classList.remove("dragover");
  if (e.dataTransfer.files.length) {
    // Use the first dropped file (you can extend this for multiple files)
    selectedFile = e.dataTransfer.files[0];
    dropZone.textContent = "Ausgewählte Datei: " + selectedFile.name;
  }
});

// Updated uploadPdf function to use the selectedFile variable
async function uploadPdf() {
  if (!selectedFile) {
    alert("Bitte eine PDF auswählen oder ziehen!");
    return;
  }
  // Immediately show a waiting message to the user
  document.getElementById("uploadResult").innerText =
    "PDF wird hochgeladen bitte warten...";

  const formData = new FormData();
  formData.append("pdf_file", selectedFile);

  try {
    const response = await fetch("/upload-pdf", {
      method: "POST",
      body: formData,
    });
    const data = await response.json();
    // Replace the waiting message with the server's response
    document.getElementById("uploadResult").innerText =
      data.message || JSON.stringify(data);
  } catch (error) {
    document.getElementById("uploadResult").innerText =
      "Fehler beim Upload der PDF.";
  }
}



  async function sendQuestion() {
    // Get the element where the answer will be displayed
    const chatResponseElement = document.getElementById("chatResponse");
    // Immediately show a waiting message
    chatResponseElement.innerText = "Antwort wird erstellt, bitte warten...";

    // Prepare the request body from the chat input field
    const userInput = document.getElementById("chatInput").value;
    const reqBody = { user_input: userInput };
    try {
      // Send the request to the /chat endpoint
      const response = await fetch("/chat", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(reqBody),
      });
      const data = await response.json();

      // Once the answer is received, update the element with the response
      chatResponseElement.innerText = data.response;
    } catch (error) {
      // In case of error, display an error message
      chatResponseElement.innerText = "Fehler beim Senden der Anfrage.";
      console.error("Error during chat request:", error);
    }
  }

  async function forget_history() {
    const response = await fetch("/forget_history", {
      method: "POST",
    });
    const data = await response.json();
    alert(data.response);
    }
    

