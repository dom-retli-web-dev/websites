// Sends the contact form in the background and shows the result under the button.
// Without JavaScript the form still posts to /api/contact, which redirects to /thank-you.
(function () {
  var form = document.querySelector(".contact-form");
  if (!form || !window.fetch) return;

  var status = form.querySelector(".form-status");
  var button = form.querySelector('button[type="submit"]');

  function show(text, kind) {
    status.textContent = text;
    status.className = "form-status" + (kind ? " is-" + kind : "");
  }

  form.addEventListener("submit", function (event) {
    event.preventDefault();
    button.disabled = true;
    show("Sending…");

    fetch(form.action, {
      method: "POST",
      body: new FormData(form),
      headers: { Accept: "application/json" }
    })
      .then(function (res) {
        return res.json().catch(function () { return {}; }).then(function (data) {
          if (res.ok && data.ok) {
            form.reset();
            show("Thank you. Your message is on its way, and I’ll reply to the email address you gave.", "ok");
          } else {
            show(data.error || "Sorry, your message could not be sent. Please try again in a moment.", "error");
          }
        });
      })
      .catch(function () {
        show("Sorry, your message could not be sent. Please check your connection and try again.", "error");
      })
      .then(function () {
        button.disabled = false;
      });
  });
})();
