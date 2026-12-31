{# For agents' button that copies the prompt for an assistant (#826). A browser that refuses the clipboard gets the prompt
   selected instead, for its own Copy command, as the README card builder does. #}
document.addEventListener("DOMContentLoaded", function () {
  var prompt = document.getElementById("ask-prompt");
  var copied = document.getElementById("ask-copied");
  document.getElementById("ask-copy").addEventListener("click", async function () {
    try {
      await navigator.clipboard.writeText(prompt.textContent);
      copied.textContent = "Prompt copied.";
    } catch (error) {
      getSelection().selectAllChildren(prompt);
      copied.textContent = "Copy the selected text using your browser's Copy command.";
    }
  });
});
